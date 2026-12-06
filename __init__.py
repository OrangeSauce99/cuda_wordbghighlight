from cudatext import *
import re


class Command:

    def __init__(self):
        self.enabled = False
        self.editor = None
        self.tag = app_proc(PROC_GET_UNIQUE_TAG, '')
        self.last_query = None
        self.bg_color = 0x00D6FF
        self.font_color = 0x000000

    def clear(self):
        if self.editor:
            self.editor.attr(MARKERS_DELETE_BY_TAG, tag=self.tag)

    def toggle(self):
        if self.enabled:
            self.enabled = False
            timer_proc(TIMER_STOP, self.poll, 0)
            self.clear()
            self.last_query = None
            msg_status('Word BGHighlight: OFF')
        else:
            self.enabled = True
            self.refresh()
            timer_proc(TIMER_START, self.poll, 150)
            msg_status('Word BGHighlight: ON')

    def poll(self, tag='', info=''):
        if not self.enabled:
            return

        props = app_proc(PROC_GET_FINDER_PROP, '')

        if not isinstance(props, dict):
            return

        query = props.get('find', '')
        options = (
            props.get('op_case', False),
            props.get('op_word', False),
            props.get('op_regex', False),
        )

        state = (query, options)

        if state != self.last_query:
            self.last_query = state
            self.refresh(props)

    def refresh(self, props=None):
        if not self.enabled:
            return

        self.clear()

        if props is None:
            props = app_proc(PROC_GET_FINDER_PROP, '')

        if not isinstance(props, dict):
            return

        search = props.get('find', '')

        if not search:
            return

        ed = Editor(0)

        if ed is None:
            return

        self.editor = ed

        case_sensitive = props.get('op_case', False)
        whole_words = props.get('op_word', False)
        regex_mode = props.get('op_regex', False)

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

                if length:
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
