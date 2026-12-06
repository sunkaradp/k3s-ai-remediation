import json
import re

from app.context import _loki_selector


def test_loki_selector_json_escapes_untrusted_label_values():
    namespace = 'demo",pod="other'
    pod = 'api\\",evil="true'
    selector = _loki_selector(namespace, pod)
    match = re.fullmatch(r"\\{namespace=(.*), pod=(.*)\\}", selector)
    assert match is not None
    assert json.loads(match.group(1)) == namespace
    assert json.loads(match.group(2)) == pod
