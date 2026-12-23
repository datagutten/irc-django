import re


def message_format_basic(message):
    control_chars = {
        '\x02': 'b',
        '\x1d': 'i',
        '\x1e': 's',
        '\x1f': 'u'
    }

    for control_char, tag in control_chars.items():
        matches_iter = re.finditer(f'{control_char}(.*?){control_char}', message)
        for matches in matches_iter:
            message = message.replace(matches.group(0), f'<{tag}>{matches.group(1)}</{tag}>')

    return message


def message_format(message):
    check = message
    matches_iter = re.finditer(r'\x03(\d{2})(?:,(\d{2}))?(.+?)(\x03|\x0f|$)', message)
    for matches in matches_iter:
        fg_color = matches.group(1)
        bg_color = matches.group(2)
        classes = f'irc-fg-{fg_color}'
        if bg_color:
            classes += f' irc-bg-{bg_color}'
        message = message.replace(matches.group(0), f'<span class="{classes}">{matches.group(3)}</span>')
        pass

    control_chars = {
        '\x02': 'irc-bold',
        '\x11': 'irc-monospace',
        '\x1d': 'irc-italic',
        '\x1e': 'irc-strikethrough',
        '\x1f': 'irc-underline'
    }

    for control_char, css in control_chars.items():
        matches_iter = re.finditer(f'{control_char}(.*?){control_char}', message)
        for matches in matches_iter:
            message = message.replace(matches.group(0), f'<span class="{css}">{matches.group(1)}</span>')

    return message
