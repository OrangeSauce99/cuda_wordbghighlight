from cudatext import *
import re


class Command:

    def __init__(self):
        self.enabled = False
        self.editor = None
        self.tag = app_proc(PROC_GET_UNIQUE_TAG, '')
        self.last_find_state = None
        self.findbar_open = False

        self.timer_callback = self._poll_find
        self.startup_callback = self._enable_after_startup
        #color of highlighted text can be changed here:
        self.bg_color = 0x00D6FF
        self.font_color = 0x000000

    def on_start2(self, ed_self):
        timer_proc(TIMER_START_ONE, self.startup_callback, 200)

    def _enable_after_startup(self, tag='', info=''):
        self.enable()

    def enable(self):
        if self.enabled:
            return

        self.enabled = True
        props, state = self._get_find_state()
        self.last_find_state = state

        if self.findbar_open:
            self._refresh_highlights(props, state)

        timer_proc(TIMER_START, self.timer_callback, 150)
        msg_status('Word BGHighlight: ON')

    def clear(self):
        """Remove this plugin's highlights from the editor it marked."""
        if self.editor is not None:
            self.editor.attr(
                MARKERS_DELETE_BY_TAG,
                tag=self.tag
            )

    def toggle(self):
        if self.enabled:
            self.enabled = False
            timer_proc(TIMER_STOP, self.timer_callback, 0)
            self.clear()
            self.last_find_state = None
            msg_status('Word BGHighlight: OFF')
        else:
            self.enable()

    def on_state_findbar(self, ed_self, state, value):
        """Respond to CudaText Find-bar show and hide notifications."""
        if state == 'hide':
            self.findbar_open = False
            self.clear()
            return

        if state == 'show':
            self.findbar_open = True

            if self.enabled:
                props, find_state = self._get_find_state()
                self.last_find_state = find_state
                self._refresh_highlights(props, find_state)

    def _get_find_state(self):
        """Read the visible Find field and its search options."""
        props = app_proc(PROC_GET_FINDER_PROP, '')

        if not isinstance(props, dict):
            return None, None

        # find_d is the text shown in the Find bar. The engine's "find"
        # value may retain an earlier search after the visible field is empty.
        search = props.get('find_d')

        if search is None:
            search = props.get('find', '')

        if not isinstance(search, str):
            search = ''

        state = (
            search,
            bool(props.get('op_case_d', props.get('op_case', False))),
            bool(props.get('op_word_d', props.get('op_word', False))),
            bool(props.get('op_regex_d', props.get('op_regex', False))),
            bool(props.get('op_insel_d', props.get('op_insel', False))),
            bool(props.get('op_wrap_d', props.get('op_wrap', False))),
            bool(props.get('op_back', False)),
            bool(props.get('op_fromcaret', False))
        )

        return props, state

    def _poll_find(self, tag='', info=''):
        """Refresh highlights when the Find text or options change."""
        if not self.enabled or not self.findbar_open:
            return

        props, state = self._get_find_state()

        if state is None:
            return

        if state != self.last_find_state:
            self.last_find_state = state
            self._refresh_highlights(props, state)

    def _refresh_highlights(self, props=None, state=None):
        """Replace this plugin's highlights with matches for the current query."""
        if not self.enabled:
            return

        if props is None or state is None:
            props, state = self._get_find_state()

        # Clear first so empty text or an invalid regex removes old highlights.
        self.clear()

        if not self.findbar_open:
            return

        if not isinstance(props, dict) or state is None:
            return

        if not state[0]:
            return

        search, case_sensitive, whole_words, regex_mode = state[:4]

        ed = Editor(0)

        if ed is None:
            return

        self.editor = ed

        if regex_mode:
            pattern = search
        else:
            pattern = re.escape(search)

        if whole_words:
            pattern = r'\b(?:' + pattern + r')\b'

        if case_sensitive:
            flags = 0
        else:
            flags = re.IGNORECASE

        try:
            expression = re.compile(pattern, flags)
        except re.error:
            return

        for y in range(ed.get_line_count()):
            line = ed.get_text_line(y)

            for match in expression.finditer(line):
                length = match.end() - match.start()

                if length <= 0:
                    continue

                ed.attr(
                    MARKERS_ADD,
                    tag=self.tag,
                    x=match.start(),
                    y=y,
                    len=length,
                    color_bg=self.bg_color,
                    color_font=self.font_color,
                    color_border=self.bg_color,
                    border_left=0,
                    border_right=0,
                    border_up=0,
                    border_down=0
                )





