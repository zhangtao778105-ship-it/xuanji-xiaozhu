"""Run with python -m unittest discover -s tests. No external model calls."""
import os
import re
import unittest
from datetime import date
from unittest.mock import patch

from app import app
from ai_interpreter import AIInterpreter, DeferredReading


class WebTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {"AI_API_ENABLED": "false"})
        env.start()
        self.addCleanup(env.stop)
        self.client = app.test_client()

    def test_deployment_version(self):
        with patch.dict(os.environ, {"RENDER_GIT_COMMIT": "a" * 40}):
            health = self.client.get("/healthz").get_json()
            self.assertEqual(health["commit"], "a" * 40)
            self.assertEqual(health["status"], "ok")

    def test_pages(self):
        for page in ("", "bazi", "liuren", "daily", "guanyin", "iching", "fengshui",
                     "encyclopedia", "encyclopedia/五行", "search", "search?q=五行"):
            with self.subTest(page=page):
                response = self.client.get("/" + page)
                self.assertEqual(response.status_code, 200)
                self.assertIn('class="site-footer"', response.get_data(as_text=True))

    def test_search_uses_original_term(self):
        html = self.client.get("/search?q=八卦").get_data(as_text=True)
        self.assertIn('value="八卦"', html)
        self.assertIn('class="search-hit"', html)

    def test_season(self):
        with patch('daily._today', return_value=date(2026, 2, 4)):
            self.assertIn('立春', self.client.get('/').get_data(as_text=True))

    def test_cache(self):
        html = self.client.get('/').get_data(as_text=True)
        assets = re.findall(r'(/static/[^"]+\?v=\d+)', html)
        self.assertGreaterEqual(len(assets), 5)
        for url in assets:
            with self.client.get(url) as response:
                self.assertEqual(response.status_code, 200)
                self.assertGreater(response.cache_control.max_age, 0)
        toss = self.client.get('/api/iching/toss')
        self.assertTrue(toss.cache_control.no_store)
        self.assertIn(toss.json['value'], [6, 7, 8, 9])

    def test_partial_toss_never_redrawn(self):
        for data in ({"toss_0": "6"}, {f"toss_{i}": "0" for i in range(6)}):
            self.assertEqual(self.client.post('/iching/result', data=data).status_code, 400)
        values = {f"toss_{i}": str(v) for i, v in enumerate([6, 7, 8, 9, 7, 6])}
        response = self.client.post('/iching/result', data=values)
        self.assertEqual(response.get_data(as_text=True).count('class="yao-line'), 6)
        self.assertTrue(response.cache_control.no_store)

    def test_disabled_ai(self):
        for module in ('iching', 'guanyin', 'liuren', 'bazi'):
            with self.subTest(module=module):
                html = self.client.post('/' + module + '/result').get_data(as_text=True)
                self.assertIn('class="site-footer"', html)
                self.assertNotIn('排盘出错', html)
                self.assertNotIn('class="pending"', html)

    @patch.dict(os.environ, {"AI_API_ENABLED": "true", "DEEPSEEK_API_KEY": "mock"})
    @patch("ai_interpreter.AIInterpreter.interpret")
    def test_old_deployment_stays_static(self, interpret):
        os.environ.pop("XUANJI_READING_MODE", None)
        self.assertFalse(AIInterpreter().enabled)
        self.assertFalse(DeferredReading().enabled)
        with patch("ai_interpreter._interpreter", None):
            for path in ('/guanyin/result', '/iching/result', '/liuren/result',
                         '/bazi/result', '/api/iching/full'):
                response = self.client.post(path)
                self.assertEqual(response.status_code, 200)
                html = response.get_data(as_text=True)
                self.assertNotIn('class="pending"', html)
                self.assertNotIn("AI 智能解签", html)
                self.assertNotIn("排盘出错", html)
            interpret.assert_not_called()

    def test_guanyin_flow(self):
        intro = self.client.get('/guanyin').get_data(as_text=True)
        self.assertIn("诚心默念所问，摇动签筒求签", intro)
        self.assertIn("4. 若三次未得圣杯，此签仅供参考。", intro)
        self.assertIn("摇动签筒 · 求取灵签", intro)
        with patch("guanyin.toss_jiaobei", return_value=("笑杯", "两面皆正")) as toss:
            html = self.client.post("/guanyin/result").get_data(as_text=True)
            self.assertEqual(toss.call_count, 3)
            for text in ("签文详解", "掷筊确认", "签诗禅解", "再求一签", "返回首页"):
                self.assertIn(text, html)

    @patch.dict(os.environ, {"XUANJI_READING_MODE": "ai", "AI_API_ENABLED": "true", "DEEPSEEK_API_KEY": "mock"})
    @patch('ai_interpreter.get_interpreter')
    def test_result_precedes_model_call(self, interpreter):
        ai = interpreter.return_value.interpret
        ai.return_value = '详解 <tag>'
        for module in ('iching', 'liuren', 'bazi'):
            with self.subTest(module=module):
                ai.reset_mock()
                response = self.client.post('/' + module + '/result', buffered=False)
                chunks = iter(response.response)
                first = b''
                for chunk in chunks:
                    first += chunk
                    if b'class="pending"' in first:
                        break
                self.assertIn(b'class="pending"', first)
                self.assertIn(b'class="card-title"', first)
                ai.assert_not_called()
                rest = b''.join(chunks).decode()
                self.assertIn('详解 &lt;tag&gt;', rest)
                self.assertIn('</html>', rest)
                ai.assert_called_once()
                self.assertEqual(ai.call_args.args[0], module)
                response.close()

    @patch.dict(os.environ, {"XUANJI_READING_MODE": "ai", "AI_API_ENABLED": "true", "DEEPSEEK_API_KEY": "mock"})
    @patch('ai_interpreter.get_interpreter', side_effect=TimeoutError)
    def test_model_timeout(self, _):
        html = self.client.post('/iching/result').get_data(as_text=True)
        self.assertIn('卦象详解', html)
        self.assertIn('暂时无法获取', html)
        self.assertIn('</html>', html)
