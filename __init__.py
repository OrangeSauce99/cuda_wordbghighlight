from cudatext import *
import re


class Command:
    def __init__(self):
        self._enabled = False
        self._editor = None
        self._tag = app_proc(PROC_GET_UNIQUE_TAG, '')
        self._bg_color = 0x00D6FF
        self._last_options = None

    # ── helpers ──────────────────────────────────────────────────────────

    def clear(self):
        if self._editor:
            self._editor.attr(MARKERS_DELETE_BY_TAG, tag=self._tag)
        self._last_options = None

    def update(self, ed):
        if not self._enabled:
            return

        props = app_proc(PROC_GET_FINDER_PROP, '')
        if not isinstance(props, dict):
            self.clear()
            return

        search = props.get('find_d', '')          # ← _d suffix
        if not search:
            self.clear()
            return

        cs  = props.get('op_case_d', False)       # ← _d suffix
        wd  = props.get('op_word_d', False)       # ← _d suffix
        rex = props.get('op_regex_d', False)      # ← _d suffix

        options = (search, cs, wd, rex)
        if options == self._last_options:
            return

        self.clear()
        self._editor = ed

        pattern = search if rex else re.escape(search)
        if wd:
            pattern = r'(?<!\w)(?:' + pattern + r')(?!\w)'

        try:
            expr = re.compile(pattern, 0 if cs else re.IGNORECASE)
        except re.error:
            return

        for y in range(ed.get_line_count()):
            line = ed.get_text_line(y)
            for m in expr.finditer(line):
                x, length = m.start(), m.end() - m.start()
                if length <= 0:
                    continue
                ed.attr(
                    MARKERS_ADD,
                    tag=self._tag,
                    x=x, y=y, len=length,
                    color_bg=self._bg_color,
                    # no color_font  → keeps default font colour
                    # no border_*   → no outline, solid fill only
                )

        self._last_options = options

    # ── event handlers ───────────────────────────────────────────────────

    def on_state_findbar(self, ed_self, state, value):
        if state == 'show':
            self._enabled = True
            self._last_options = None
            self.update(ed_self)
        elif state == 'hide':
            self.clear()
            self._enabled = False

    def on_caret_slow(self, ed_self):
        """Fires after every caret move, including incremental-search
        moves triggered by typing in the find bar."""
        if self._enabled:
            self._last_options = None
            self.update(ed_self)

    def on_change(self, ed):
        if self._enabled:
            self._last_options = None
            self.update(ed)

    # ── user command ─────────────────────────────────────────────────────

    def toggle(self):
        self._enabled = not self._enabled

        if self._enabled:
            app_proc(PROC_EVENTS_SUB,
                     'cuda_find_bg;on_change,on_caret_slow,on_state_findbar;;')
            self._last_options = None
            self.update(ed)
            msg_status('Find Background Highlight: ON')
        else:
            app_proc(PROC_EVENTS_UNSUB,
                     'cuda_find_bg;on_change,on_caret_slow,on_state_findbar;;')
            self.clear()
            msg_status('Find Background Highlight: OFF') 
