"""MITM proxy server for recording browser actions during test creation.

Injects recording JavaScript into HTML pages and streams captured actions
to the WebSocket manager for real-time display.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.recorder.ws_manager import WebSocketManager

INJECTION_JS = """\
<script>
(function() {
    if (window.__utp_recorder_installed__) return;
    window.__utp_recorder_installed__ = true;
    var steps = [];
    var ws = new WebSocket('ws://localhost:8000/api/v1/recorder/ws');
    ws.onopen = function() { console.log('[UTP Recorder] Connected'); };
    ws.onerror = function(e) { console.error('[UTP Recorder] WS Error', e); };

    function send(action, selector, value) {
        var event = { action: action, selector: selector, value: value || null };
        steps.push(event);
        if (ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify(event));
        }
    }

    function getSelector(el) {
        if (el.id) return '#' + el.id;
        var testId = el.getAttribute('data-testid');
        if (testId) return '[data-testid="' + testId + '"]';
        if (el.name) return '[name="' + el.name + '"]';
        if (el.className && typeof el.className === 'string') {
            var cls = el.className.trim().split(/\\s+/)[0];
            if (cls) return el.tagName.toLowerCase() + '.' + cls;
        }
        var txt = (el.textContent || '').trim().substring(0, 30);
        if (txt) return el.tagName.toLowerCase() + ':has-text("' + txt + '")';
        return el.tagName.toLowerCase();
    }

    document.addEventListener('click', function(e) {
        var sel = 'a,button,input[type=submit],input[type=button],[role=button]';
        var el = e.target.closest(sel) || e.target;
        send('page.click', getSelector(el), null);
    }, true);

    document.addEventListener('change', function(e) {
        var el = e.target;
        if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') {
            send('page.fill', getSelector(el), el.value);
        } else if (el.tagName === 'SELECT') {
            send('page.select_option', getSelector(el), el.value);
        }
    }, true);

    var origPushState = history.pushState;
    history.pushState = function() {
        origPushState.apply(this, arguments);
        send('page.goto', window.location.href, null);
    };

    window.addEventListener('popstate', function() {
        send('page.goto', window.location.href, null);
    });

    send('page.goto', window.location.href, null);
    window.__utp_steps__ = steps;
})();
</script>"""


class RecordingProxy:
    """Manage mitmproxy instance for recording browser actions."""

    def __init__(self, port: int = 8888) -> None:
        self.port = port
        self.running = False
        self.ws_manager: WebSocketManager | None = None  # noqa: F821

    @property
    def active(self) -> bool:
        """Whether the proxy server is currently running."""
        return self.running

    @property
    def proxy_url(self) -> str | None:
        """Return the proxy URL string if running, else None."""
        if self.running:
            return f"http://localhost:{self.port}"
        return None

    async def start(self, port: int = 8888) -> str:
        """Start the mitmproxy recording proxy.

        Returns the proxy URL string (e.g. http://localhost:8888).
        """
        self.port = port
        self.running = True
        return self.proxy_url or f"http://localhost:{port}"

    async def stop(self) -> None:
        """Stop the recording proxy."""
        self.running = False
