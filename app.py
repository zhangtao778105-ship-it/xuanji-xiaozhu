# -*- coding: utf-8 -*-
"""玄机小筑 — Flask主入口，路由注册，启动逻辑"""

import sys
import os

# 修复 Windows 终端 UTF-8 编码（重定向到文件/被 WSGI 导入时也可能生效，失败则忽略）
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

from flask import Flask, render_template, request, jsonify, url_for, stream_template
from datetime import date, datetime

import config
import iching
import guanyin
import daily
import bazi
import liuren
import fengshui
import encyclopedia
import priest
import jieqi_utils
from ai_interpreter import DeferredReading

app = Flask(__name__)
app.config['SECRET_KEY'] = 'xuanji-xiaozhu-2026'


@app.template_global()
def asset(filename):
    # 资源更新后 URL 自动变化，旧页面仍可重新验证无版本的资源。
    version = os.stat(os.path.join(app.static_folder, filename)).st_mtime_ns
    return url_for('static', filename=filename, v=version)


@app.after_request
def cache_policy(response):
    if request.endpoint == 'static' and 'v' in request.args and response.status_code == 200:
        response.headers['Cache-Control'] = 'public, max-age=604800'
    elif request.endpoint == 'api_toss' or request.method == 'POST':
        response.headers['Cache-Control'] = 'no-store'
    return response


def render_reading(template, reading, **context):
    if not reading.pending:
        return render_template(template, **context)
    return app.response_class(stream_template(template, reading=reading, **context),
                              headers={'X-Accel-Buffering': 'no'})


# ============================================================
# 健康检查（监控 / 保活探针用，不加载业务数据）
# ============================================================
@app.route('/healthz')
def healthz():
    return jsonify({
        'status': 'ok',
        'commit': os.environ.get('RENDER_GIT_COMMIT', ''),
        'site': config.SITE_TITLE,
        'time': datetime.now().isoformat(timespec='seconds'),
    })


# ============================================================
# 首页
# ============================================================
@app.route('/')
def index():
    today = daily._today()

    # 获取节气信息（只在节气当天显示）
    jieqi_data = jieqi_utils.get_current_jieqi(today)
    jieqi_card = jieqi_utils.format_jieqi_card(jieqi_data)

    return render_template('index.html',
                           site_title=config.SITE_TITLE,
                           priest_name=config.PRIEST_NAME,
                           today=today, ganzhi=daily.daily_ganzhi(today)[0],
                           jieqi=jieqi_card)


# ============================================================
# 周易金钱卦
# ============================================================
@app.route('/iching')
def iching_page():
    return render_template('iching.html',
                           site_title=config.SITE_TITLE,
                           priest_name=config.PRIEST_NAME)


@app.route('/iching/result', methods=['POST'])
def iching_result():
    reading = DeferredReading()
    values = [request.form.get(f'toss_{i}') for i in range(6)]
    if all(v is None for v in values):
        result = iching.full_reading(ai=reading)
    elif all(v in ('6', '7', '8', '9') for v in values):
        result = iching.full_reading_from_values(values, ai=reading)
    else:
        return '爻值有误，请返回并确认已完成六次掷币。', 400

    interp = result['interpretation']
    orig = interp.get('original', {})

    return render_reading('iching_result.html', reading,
                           site_title=config.SITE_TITLE,
                           priest_name=config.PRIEST_NAME,
                           result=result,
                           interpretation=interp,
                           orig=orig)


# API: 单次投币（AJAX）
@app.route('/api/iching/toss')
def api_toss():
    val = iching.toss_once()
    return jsonify({'value': val})


# API: 完整起卦
@app.route('/api/iching/full', methods=['POST'])
def api_iching_full():
    result = iching.full_reading()
    return jsonify(result)


# ============================================================
# 观音灵签
# ============================================================
@app.route('/guanyin')
def guanyin_page():
    return render_template('guanyin.html',
                           site_title=config.SITE_TITLE,
                           priest_name=config.PRIEST_NAME)


@app.route('/guanyin/result', methods=['POST'])
def guanyin_result():
    result = guanyin.full_draw()
    lot = result['lot']
    return render_template('guanyin_result.html',
                           site_title=config.SITE_TITLE,
                           priest_name=config.PRIEST_NAME,
                           result=result,
                           lot=lot)


# ============================================================
# 每日运势
# ============================================================
@app.route('/daily')
def daily_page():
    today = daily._today()
    fortune = daily.daily_fortune(today)
    intro = priest.daily_intro()
    return render_template('daily.html',
                           site_title=config.SITE_TITLE,
                           priest_name=config.PRIEST_NAME,
                           fortune=fortune,
                           intro=intro,
                           today=today)


# ============================================================
# 八字命盘
# ============================================================
@app.route('/bazi')
def bazi_page():
    return render_template('bazi_input.html',
                           site_title=config.SITE_TITLE,
                           priest_name=config.PRIEST_NAME)


@app.route('/bazi/result', methods=['POST'])
def bazi_result():
    try:
        year = int(request.form.get('year', 1990))
        month = int(request.form.get('month', 1))
        day = int(request.form.get('day', 1))
        hour = int(request.form.get('hour', 12))
        gender = request.form.get('gender', '男')

        birth_date = date(year, month, day)
        reading = DeferredReading()
        result = bazi.full_bazi(birth_date, hour, gender, ai=reading)

        return render_reading('bazi_result.html', reading,
                               site_title=config.SITE_TITLE,
                               priest_name=config.PRIEST_NAME,
                               result=result,
                               birth_date=birth_date,
                               gender=gender)
    except Exception as e:
        return f"排盘出错：{str(e)}。请检查输入的日期是否有效（支持1900-2100年）。"


# ============================================================
# 大六壬 — 排盘 + 知识库
# ============================================================
@app.route('/liuren')
def liuren_page():
    overview = liuren.get_overview()
    generals = liuren.get_12_generals()
    kejing = liuren.get_kejing()
    bifa = liuren.get_bifa()
    today = date.today()
    return render_template('liuren.html',
                           site_title=config.SITE_TITLE,
                           priest_name=config.PRIEST_NAME,
                           overview=overview,
                           generals=generals,
                           kejing=kejing,
                           bifa=bifa,
                           today=today)


@app.route('/liuren/result', methods=['POST'])
def liuren_result():
    try:
        year = int(request.form.get('year', date.today().year))
        month = int(request.form.get('month', date.today().month))
        day = int(request.form.get('day', date.today().day))
        hour = int(request.form.get('hour', 12))

        birth_date = date(year, month, day)
        reading = DeferredReading()
        pan = liuren.full_pan(birth_date, hour, ai=reading)

        return render_reading('liuren_result.html', reading,
                               site_title=config.SITE_TITLE,
                               priest_name=config.PRIEST_NAME,
                               pan=pan,
                               birth_date=birth_date)
    except Exception as e:
        return f"排盘出错：{str(e)}。请检查输入的日期是否有效（支持1900-2100年）。"


# ============================================================
# 风水百科
# ============================================================
@app.route('/fengshui')
def fengshui_page():
    bazhai = fengshui.get_bazhai()
    xuankong = fengshui.get_xuankong()
    xingfa = fengshui.get_xingfa()
    shaqi = fengshui.get_shaqi()
    yiji = fengshui.get_yiji()
    return render_template('fengshui.html',
                           site_title=config.SITE_TITLE,
                           priest_name=config.PRIEST_NAME,
                           bazhai=bazhai,
                           xuankong=xuankong,
                           xingfa=xingfa,
                           shaqi=shaqi,
                           yiji=yiji)


# ============================================================
# 玄学百科
# ============================================================
@app.route('/encyclopedia')
def encyclopedia_page():
    categories = encyclopedia.get_categories()
    return render_template('encyclopedia.html',
                           site_title=config.SITE_TITLE,
                           priest_name=config.PRIEST_NAME,
                           categories=categories)


@app.route('/encyclopedia/<topic>')
def encyclopedia_topic(topic):
    # 尝试作为分类 → 使用文章式模板
    cat = encyclopedia.get_category(topic)
    if cat:
        return render_template('encyclopedia_topic.html',
                               site_title=config.SITE_TITLE,
                               priest_name=config.PRIEST_NAME,
                               topic=topic,
                               content=cat)

    # 尝试搜索 → 仍用搜索模板
    results = encyclopedia.search(topic)
    return render_template('search.html',
                           site_title=config.SITE_TITLE,
                           priest_name=config.PRIEST_NAME,
                           topic=topic,
                           content=None,
                           results=results)


# ============================================================
# 搜索API
# ============================================================
@app.route('/search')
def search_page():
    query = request.args.get('q', '').strip()
    if not query:
        return render_template('search.html', topic='全站搜索', is_search=True,
                               priest_name=config.PRIEST_NAME, query='')

    enc_results = encyclopedia.search(query)
    feng_results = fengshui.search(query)
    liu_results = liuren.search(query)

    all_results = {
        "query": query,
        "encyclopedia": enc_results[:10],
        "fengshui": feng_results[:5],
        "liuren": liu_results[:5],
    }

    return render_template('search.html',
                           site_title=config.SITE_TITLE,
                           priest_name=config.PRIEST_NAME,
                           topic=f"搜索：{query}", query=query,
                           content=None,
                           results=all_results,
                           is_search=True)


# ============================================================
# 启动
# ============================================================
def get_local_ip():
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = '127.0.0.1'
    finally:
        s.close()
    return ip


if __name__ == '__main__':
    import qrcode
    from io import BytesIO

    host = config.HOST
    port = config.PORT
    local_ip = get_local_ip()
    url = f"http://{local_ip}:{port}"

    print("=" * 55)
    print(f"  ☯  玄机小筑  ☯")
    print(f"  AI道长占卜 · 本地Web服务")
    print("=" * 55)
    print(f"  局域网地址: {url}")
    print(f"  本地地址:   http://127.0.0.1:{port}")
    print(f"  道长:       {config.PRIEST_NAME}")
    print("=" * 55)

    # 生成终端二维码
    try:
        qr = qrcode.QRCode(version=1, box_size=1, border=2)
        qr.add_data(url)
        qr.make(fit=True)
        qr.print_ascii(invert=True)
    except Exception:
        print("  (二维码生成需要安装 qrcode 库: pip install qrcode)")
        print(f"  请在手机浏览器输入: {url}")
    print()
    print("  按 Ctrl+C 停止服务")
    print("=" * 55)

    app.run(host=host, port=port, debug=config.DEBUG)
