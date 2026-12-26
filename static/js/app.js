// 结果页可能仍在传输 AI 详解，导航和折叠按钮应立即可用。
(() => {
    const byId = id => document.getElementById(id);
    const reduced = matchMedia('(prefers-reduced-motion: reduce)');
    const delay = ms => new Promise(resolve => setTimeout(resolve, reduced.matches ? 0 : ms));

    function menu(open) {
        byId('navToggle').setAttribute('aria-expanded', String(open));
        byId('navMenu').classList.toggle('open', open);
    }

    document.addEventListener('click', event => {
        const toggle = byId('navToggle');
        if (toggle) {
            if (toggle.contains(event.target)) menu(toggle.getAttribute('aria-expanded') !== 'true');
            else if (byId('navMenu').classList.contains('open')) menu(false);
        }
        const header = event.target.closest('.accordion-header');
        if (header) {
            const open = header.nextElementSibling.classList.toggle('open');
            header.setAttribute('aria-expanded', String(open));
        }
    });
    document.addEventListener('keydown', event => {
        if (event.key === 'Escape' && byId('navMenu')?.classList.contains('open')) {
            menu(false);
            byId('navToggle').focus();
        }
    });
    document.addEventListener('focusin', event => {
        if (!event.target.closest('.top-nav') && byId('navMenu')?.classList.contains('open')) menu(false);
    });

    function initToss(form) {
        const button = byId('tossBtn');
        const status = byId('resultDisplay');
        const coins = form.querySelectorAll('.coin');
        const lines = form.querySelectorAll('.progress li');
        const names = ['老阴', '少阳', '少阴', '老阳'];
        let count = 0;

        function nextLabel() {
            return count === 6 ? '卦成 · 查看结果' : '掷第 ' + (count + 1) + ' 次 · 共 6 次';
        }
        button.addEventListener('click', async () => {
            if (button.disabled) return;
            if (count === 6) {
                form.requestSubmit();
                return;
            }
            button.disabled = true;
            button.textContent = '掷币中…';
            const controller = new AbortController();
            const timer = setTimeout(() => controller.abort(), 10000);
            form.classList.add('tossing');
            try {
                // 网络请求和翻币动画同时开始，慢网络无需额外等待。
                const [value] = await Promise.all([
                    fetch('/api/iching/toss', {signal: controller.signal, cache: 'no-store'})
                        .then(response => {
                            if (!response.ok) throw Error('HTTP ' + response.status);
                            return response.json();
                        }).then(data => data.value),
                    delay(500)
                ]);
                if (![6, 7, 8, 9].includes(value)) throw Error('Invalid toss');
                coins.forEach((coin, i) => {
                    coin.textContent = i < value - 6 ? '阳' : '阴';
                });
                const input = document.createElement('input');
                input.type = 'hidden';
                input.name = 'toss_' + count;
                input.value = value;
                form.append(input);
                const line = lines[count];
                const changing = value === 6 || value === 9;
                line.classList.add('done', value % 2 ? 'yang' : 'yin');
                line.classList.toggle('changing', changing);
                line.querySelector('small').textContent = names[value - 6];
                count++;
                status.textContent = '第 ' + count + ' 爻 · ' + names[value - 6] +
                    (changing ? '（变爻）' : '') + (count === 6 ? ' · 六爻已成' : '');
                button.textContent = nextLabel();
            } catch {
                status.textContent = '未能取得第 ' + (count + 1) + ' 爻，请重试。已掷结果保留。';
                button.textContent = '重试第 ' + (count + 1) + ' 次';
            } finally {
                clearTimeout(timer);
                form.classList.remove('tossing');
                button.disabled = false;
            }
        });
        form.addEventListener('submit', event => {
            if (count !== 6 || button.disabled) return event.preventDefault();
            if (!navigator.onLine) {
                event.preventDefault();
                status.textContent = '网络已断开，六爻已保留，请联网后再次查看。';
                return;
            }
            button.disabled = true;
            button.textContent = '正在解卦…';
        });
        window.addEventListener('pageshow', event => {
            if (event.persisted && count === 6) {
                button.textContent = nextLabel();
                button.disabled = false;
            }
        });
    }

    function initDraw(form) {
        const button = byId('drawBtn');
        const status = form.querySelector('[role=status]');
        const label = button.textContent;
        const initial = status.textContent;
        form.addEventListener('submit', async event => {
            event.preventDefault();
            if (button.disabled) return;
            if (!navigator.onLine) {
                status.textContent = '网络已断开，请联网后重试。';
                return;
            }
            button.disabled = true;
            form.classList.add('drawing');
            status.textContent = '签筒轻摇，静候一签…';
            button.textContent = '正在求签…';
            await delay(850);
            status.textContent = '已出签，正在掷筊确认…';
            form.submit();
        });
        window.addEventListener('pageshow', event => {
            if (!event.persisted) return;
            button.disabled = false;
            form.classList.remove('drawing');
            button.textContent = label;
            status.textContent = initial;
        });
    }

    function init() {
        if (byId('tossForm')) initToss(byId('tossForm'));
        if (byId('drawForm')) initDraw(byId('drawForm'));
        const dateForm = byId('day')?.form;
        if (dateForm) {
            const { year, month, day } = dateForm.elements;
            const updateDays = () => {
                if (!year.validity.valid) return;
                const days = new Date(Number(year.value), Number(month.value), 0).getDate();
                if (Number(day.value) > days) day.value = String(days);
                for (const opt of day.options) opt.disabled = Number(opt.value) > days;
            };
            year.addEventListener('change', updateDays);
            month.addEventListener('change', updateDays);
            updateDays();
        }
    }
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
    else init();
})();
