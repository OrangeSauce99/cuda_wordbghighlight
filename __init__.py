import os

from cudatext import *
import cudax_lib as appx


CONFIG_FILE = os.path.join(app_path(APP_DIR_SETTINGS), 'plugins.ini')
CONFIG_SECTION = 'wordbghighlight'

DEFAULT_BG_COLOR = '#00d6ff'
DEFAULT_FONT_COLOR = '#000000'


def read_color(key, default):
    value = ini_read(CONFIG_FILE, CONFIG_SECTION, key, default)

    try:
        return appx.html_color_to_int(value)
    except Exception:
        print('Word BGHighlight: invalid', key, 'color:', value)
        return appx.html_color_to_int(default)


class Command:

    def __init__(self):
        self.enabled = False
        self.findbar_open = False
        self.editor = None
        self.last_find_state = None
        self.tag = app_proc(PROC_GET_UNIQUE_TAG, '')

        self.bg_color = read_color('color_bg', DEFAULT_BG_COLOR)
        self.font_color = read_color('color_font', DEFAULT_FONT_COLOR)

        self.timer_callback = self._poll_find
        self.startup_callback = self._enable_after_startup

    def on_start2(self, ed_self):
        timer_proc(TIMER_START_ONE, self.startup_callback, 200)

    def _enable_after_startup(self, tag='', info=''):
        self.enable()

    def config(self):
        ini_write(
            CONFIG_FILE,
            CONFIG_SECTION,
            'color_bg',
            appx.int_to_html_color(self.bg_color)
        )
        ini_write(
            CONFIG_FILE,
            CONFIG_SECTION,
            'color_font',
            appx.int_to_html_color(self.font_color)
        )
        file_open(CONFIG_FILE)

        lines = [ed.get_text_line(i) for i in range(ed.get_line_count())]
        try:
            index = lines.index('[' + CONFIG_SECTION + ']')
            ed.set_caret(0, index)
        except:
            pass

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

    def toggle(self):
        if self.enabled:
            self.enabled = False
            timer_proc(TIMER_STOP, self.timer_callback, 0)
            self.clear()
            self.last_find_state = None
            msg_status('Word BGHighlight: OFF')
        else:
            self.enable()

    def clear(self):
        if self.editor is not None:
            self.editor.attr(
                MARKERS_DELETE_BY_TAG,
                tag=self.tag
            )
            self.editor = None

    def on_state_findbar(self, ed_self, state, value):
        if state == 'hide':
            self.findbar_open = False
            self.clear()

        elif state == 'show':
            self.findbar_open = True
            props, find_state = self._get_find_state()
            self.last_find_state = find_state

            if self.enabled:
                self._refresh_highlights(props, find_state)

    def _get_find_state(self):
        props = app_proc(PROC_GET_FINDER_PROP, '')

        if not isinstance(props, dict):
            return None, None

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
            bool(props.get('op_insel_d', props.get('op_insel', False)))
        )

        return props, state

    def _poll_find(self, tag='', info=''):
        if not self.enabled or not self.findbar_open:
            return

        props, state = self._get_find_state()
        if state is None:
            return

        if state != self.last_find_state:
            self.last_find_state = state
            self._refresh_highlights(props, state)

    def _build_find_options(self, state):
        search, case_sensitive, whole_words, regex_mode, in_selection = state
        options = ''

        if regex_mode:
            options += 'r'
        if case_sensitive:
            options += 'c'
        if whole_words:
            options += 'w'
        if in_selection:
            options += 's'

        return options

    def _refresh_highlights(self, props=None, state=None):
        if not self.enabled:
            return

        if props is None or state is None:
            props, state = self._get_find_state()

        self.clear()

        if not self.findbar_open:
            return
        if not isinstance(props, dict) or state is None:
            return

        search = state[0]
        if not search or ed is None:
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

            matches = finder_proc(finder, FINDER_FIND_ALL)

            if not isinstance(matches, (list, tuple)):
                return

            self.editor = ed

            for match in matches:
                if len(match) != 4:
                    continue

                x_begin, y_begin, x_end, y_end = match

                if y_begin != y_end:
                    continue

                length = x_end - x_begin
                if length <= 0:
                    continue

                ed.attr(
                    MARKERS_ADD,
                    tag=self.tag,
                    x=x_begin,
                    y=y_begin,
                    len=length,
                    color_bg=self.bg_color,
                    color_font=self.font_color,
                    color_border=self.bg_color,
                    border_left=0,
                    border_right=0,
                    border_up=0,
                    border_down=0
                )

        except Exception as error:
            print('Word BGHighlight: finder failed:', error)

        finally:
            if finder is not None:
                finder_proc(finder, FINDER_FREE)
