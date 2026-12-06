
from cudatext import *
import re

class Command:

    def __init__(self):
        self.enabled = False
        self.editor = None
        self.tag = app_proc(PROC_GET_UNIQUE_TAG, '')

        # Highlight colors
        self.bg_color = 0x00D6FF
        self.font_color = 0x000000

    def clear(self):
        """Remove this plugin's previous highlights."""

        if self.editor is not None:
            self.editor.attr(
                MARKERS_DELETE_BY_TAG,
                tag=self.tag
            )

    def toggle(self):
        """Toggle background highlighting."""

        if self.enabled:
            self.enabled = False
            self.clear()
            msg_status('Word BGHighlight: OFF')

        else:
            self.enabled = True
            self.highlight()

    def highlight(self):
        """Highlight all occurrences of the Find text."""

        if not self.enabled:
            return

        # Get currently active editor.
        ed = Editor(0)

        if ed is None:
            msg_status('No active editor')
            return

        # Clear previous highlights.
        self.clear()

        self.editor = ed

        # Get Find bar properties.
        props = app_proc(PROC_GET_FINDER_PROP, '')

        if not isinstance(props, dict):
            msg_status('Cannot read Find properties')
            return

        search = props.get('find', '')

        if not search:
            msg_status('Find field is empty')
            return

        # Find options.
        case_sensitive = props.get('op_case', False)
        whole_words = props.get('op_word', False)
        regex_mode = props.get('op_regex', False)

        # Build search expression.
        pattern = search if regex_mode else re.escape(search)

        if whole_words:
            pattern = r'\b(?:' + pattern + r')\b'

        flags = 0 if case_sensitive else re.IGNORECASE

        try:
            expression = re.compile(pattern, flags)

        except re.error as error:
            msg_status('Invalid regex: ' + str(error))
            return

        # Apply background attributes.
        count = 0

        for y in range(ed.get_line_count()):

            line = ed.get_text_line(y)

            for match in expression.finditer(line):

                x = match.start()
                length = match.end() - x

                if length <= 0:
                    continue

                ed.attr(
                    MARKERS_ADD,
                    tag=self.tag,
                    x=x,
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

                count += 1

        msg_status(
            'Word BGHighlight: ON | Matches: ' + str(count)
        )
