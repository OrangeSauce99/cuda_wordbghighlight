from cudatext import *
import re
import time


class Command:

    def __init__(self):
        self.enabled = False
        self.editor = None
        self.tag = app_proc(PROC_GET_UNIQUE_TAG, '')
        self.last_find_state = None
        self.pending_find_state = None
        self.pending_find_time = 0

        self.find_delay = 0.3
        self.timer_callback = self._poll_find
        self.startup_callback = self._enable_after_startup

        self.bg_color = 0x00D6FF
        self.font_color = 0x000000

    def on_start2(self, ed_self):
        """Schedule automatic activation after the UI starts."""
        timer_proc(TIMER_START_ONE, self.startup_callback, 200)

    def _enable_after_startup(self, tag='', info=''):
        """Enable the plugin once CudaText has finished starting."""
        self.enable()

    def enable(self):
        """Enable highlighting and start watching the Find bar."""
        if self.enabled:
            return

        self.enabled = True
        props, state = self._get_find_state()
        self.last_find_state = state

        self._refresh_highlights(props, state)
        self._find_match(props, state)

        timer_proc(TIMER_START, self.timer_callback, 150)
        msg_status('Word BGHighlight: ON')

    def clear(self):
        """Remove this plugin's previous highlights."""
        if self.editor is not None:
            self.editor.attr(
                MARKERS_DELETE_BY_TAG,
                tag=self.tag
            )

    def toggle(self):
        """Toggle the plugin off or on."""
        if self.enabled:
            self.enabled = False
            timer_proc(TIMER_STOP, self.timer_callback, 0)
            self.clear()
            self.last_find_state = None
            self.pending_find_state = None
            msg_status('Word BGHighlight: OFF')
        else:
            self.enable()

    def _get_find_state(self):
        """Read Find settings and create a value for change detection."""
        props = app_proc(PROC_GET_FINDER_PROP, '')

        if not isinstance(props, dict):
            return None, None

        state = (
            props.get('find', ''),
            props.get('op_case', False),
            props.get('op_word', False),
            props.get('op_regex', False),
            props.get('op_insel', False),
            props.get('op_wrap', False),
            props.get('op_back', False),
            props.get('op_fromcaret', False)
        )

        return props, state

    def _poll_find(self, tag='', info=''):
        """Refresh highlights and find the query after typing stops."""
        if not self.enabled:
            return

        props, state = self._get_find_state()

        if state is None:
            return

        if state != self.last_find_state:
            self.last_find_state = state
            self.pending_find_state = state
            self.pending_find_time = time.monotonic()
            self._refresh_highlights(props, state)
            return

        if (
            self.pending_find_state == state
            and time.monotonic() - self.pending_find_time >= self.find_delay
        ):
            self.pending_find_state = None
            self._find_match(props, state)

    def _build_find_options(self, state):
        """Convert Find-bar options to the Finder API option string."""
        (
            search,
            case_sensitive,
            whole_words,
            regex_mode,
            in_selection,
            wrap,
            backward,
            from_caret
        ) = state

        options = ''

        if regex_mode:
            options += 'r'
        if case_sensitive:
            options += 'c'
        if whole_words:
            options += 'w'
        if in_selection:
            options += 's'
        if wrap:
            options += 'a'
        if backward:
            options += 'b'
        if from_caret:
            options += 'f'

        return options

    def _find_match(self, props, state):
        """Move the caret to the next match for the current query."""
        if not self.enabled or not isinstance(props, dict) or state is None:
            return

        search = state[0]

        if not search:
            return

        pattern = search if state[3] else re.escape(search)

        if state[2]:
            pattern = r'\b(?:' + pattern + r')\b'

        flags = 0 if state[1] else re.IGNORECASE

        try:
            re.compile(pattern, flags)
        except re.error:
            return

        ed = Editor(0)

        if ed is None:
            return

        finder = None

        try:
            finder = finder_proc(0, FINDER_CREATE)

            if finder is None:
                return

            finder_proc(finder, FINDER_SET_ED, ed.h)
            finder_proc(finder, FINDER_SET_FINDTEXT, search)
            finder_proc(
                finder,
                FINDER_SET_OPT,
                self._build_find_options(state)
            )
            finder_proc(finder, FINDER_FIND, setcaret=True)

        except Exception as error:
            print('Word BGHighlight: automatic Find failed:', error)

        finally:
            if finder is not None:
                finder_proc(finder, FINDER_FREE)

    def _refresh_highlights(self, props=None, state=None):
        """Clear old highlights and apply them for the current query."""
        if not self.enabled:
            return

        if props is None or state is None:
            props, state = self._get_find_state()

        self.clear()

        if not isinstance(props, dict) or state is None:
            return

        search, case_sensitive, whole_words, regex_mode = state[:4]

        if not search:
            return

        ed = Editor(0)

        if ed is None:
            return

        self.editor = ed

        pattern = search if regex_mode else re.escape(search)

        if whole_words:
            pattern = r'\b(?:' + pattern + r')\b'

        flags = 0 if case_sensitive else re.IGNORECASE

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
