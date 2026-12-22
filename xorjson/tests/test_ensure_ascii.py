# SPDX-License-Identifier: (Apache-2.0 OR MIT)
# Several cases are adapted from DeflateAwning's OPT_ENSURE_ASCII branch of orjson.

import dataclasses
import datetime
import json

import pytest

import xorjson

from .util import needs_data, read_fixture_obj


def stdlib_dumps(obj, indent=False, sort_keys=False) -> bytes:
    return json.dumps(
        obj,
        ensure_ascii=True,
        indent=2 if indent else None,
        separators=None if indent else (",", ":"),
        sort_keys=sort_keys,
    ).encode()


class TestEnsureAscii:
    def test_all_ascii(self):
        obj = {"a": "b", "c": {"d": True}, "e": [1, 2]}
        assert xorjson.dumps(obj, option=xorjson.OPT_ENSURE_ASCII) == b'{"a":"b","c":{"d":true},"e":[1,2]}'

    def test_emoji_key(self):
        obj = {"🤨": "b", "c": {"d": True}, "e": [1, 2]}
        assert xorjson.dumps(obj, option=xorjson.OPT_ENSURE_ASCII) == b'{"\\ud83e\\udd28":"b","c":{"d":true},"e":[1,2]}'

    def test_basic_multilingual_plane(self):
        obj = {"ni_hao": "你_好"}
        assert xorjson.dumps(obj, option=xorjson.OPT_ENSURE_ASCII) == b'{"ni_hao":"\\u4f60_\\u597d"}'

    def test_round_trip(self):
        obj = {"ni_hao": "你_好", "emoji": "🍉"}
        dumped = xorjson.dumps(obj, option=xorjson.OPT_ENSURE_ASCII)
        assert dumped == b'{"ni_hao":"\\u4f60_\\u597d","emoji":"\\ud83c\\udf49"}'
        assert xorjson.loads(dumped) == obj

    def test_output_is_ascii(self):
        value = "".join(chr(i) for i in range(0x20, 0x3000)) + "😀𝄞\U0010ffff"
        dumped = xorjson.dumps(value, option=xorjson.OPT_ENSURE_ASCII)
        assert dumped.isascii()
        assert xorjson.loads(dumped) == value

    @pytest.mark.parametrize(
        "value",
        [
            "",
            "a",
            '"',
            "\\",
            "\x00",
            "\x1f",
            "\x7f",
            "\x80",
            "é",
            "߿",
            "ࠀ",
            "￿",
            "\U00010000",
            "\U0010ffff",
            "".join(map(chr, range(0x80))),
            "a" * 100 + "é",
            "é" + "a" * 100,
            '"é\\😀\n',
        ],
    )
    def test_matches_stdlib(self, value):
        assert xorjson.dumps(value, option=xorjson.OPT_ENSURE_ASCII) == stdlib_dumps(value)

    @pytest.mark.parametrize("length", [1, 15, 16, 17, 31, 32, 33, 255, 256, 4097])
    @pytest.mark.parametrize("char", ["é", "😀", "\x7f", '"'])
    def test_escape_at_vector_boundaries(self, length, char):
        for value in ("a" * length + char, char + "a" * length, "a" * length + char * 3):
            assert xorjson.dumps(value, option=xorjson.OPT_ENSURE_ASCII) == stdlib_dumps(value)

    def test_large_string(self):
        value = "a" * (1 << 20) + "é" + "a" * 7 + "😀" * 1000
        assert xorjson.dumps({"k": value}, option=xorjson.OPT_ENSURE_ASCII) == stdlib_dumps({"k": value})

    def test_default_output_unchanged(self):
        assert xorjson.dumps("é😀\x7f") == '"é😀\x7f"'.encode()

    def test_sort_keys(self):
        obj = {"b": 1, "a": 2, "c🤨": "d🔥"}
        assert xorjson.dumps(obj, option=xorjson.OPT_ENSURE_ASCII | xorjson.OPT_SORT_KEYS) == b'{"a":2,"b":1,"c\\ud83e\\udd28":"d\\ud83d\\udd25"}'

    def test_non_str_keys(self):
        obj = {1: 1, "a🔥": 2, datetime.date(1970, 1, 1): "é"}
        assert xorjson.dumps(obj, option=xorjson.OPT_ENSURE_ASCII | xorjson.OPT_NON_STR_KEYS) == b'{"1":1,"a\\ud83d\\udd25":2,"1970-01-01":"\\u00e9"}'

    def test_options(self):
        obj = {
            1: 1,
            "b": True,
            "a": datetime.datetime(1970, 1, 1),
            "d🔥": "e🤨",
        }
        assert (
            xorjson.dumps(
                obj,
                option=xorjson.OPT_ENSURE_ASCII | xorjson.OPT_SORT_KEYS | xorjson.OPT_NON_STR_KEYS | xorjson.OPT_NAIVE_UTC,
            )
            == b'{"1":1,"a":"1970-01-01T00:00:00+00:00","b":true,"d\\ud83d\\udd25":"e\\ud83e\\udd28"}'
        )

    def test_indent(self):
        obj = {"é": ["😀", {"k": "ü"}], "e": []}
        assert xorjson.dumps(obj, option=xorjson.OPT_ENSURE_ASCII | xorjson.OPT_INDENT_2) == stdlib_dumps(obj, indent=True)

    def test_empty_containers(self):
        obj = [{}, [[[]]], {"key": []}]
        assert xorjson.dumps(obj, option=xorjson.OPT_ENSURE_ASCII) == b'[{},[[[]]],{"key":[]}]'

    def test_dataclass(self):
        @dataclasses.dataclass
        class Record:
            café: str

        assert xorjson.dumps(Record("thé"), option=xorjson.OPT_ENSURE_ASCII) == b'{"caf\\u00e9":"th\\u00e9"}'

    def test_str_subclass(self):
        class Text(str):
            pass

        assert xorjson.dumps(Text("é"), option=xorjson.OPT_ENSURE_ASCII) == b'"\\u00e9"'

    def test_fragment_is_not_escaped(self):
        assert xorjson.dumps(xorjson.Fragment('"é"'), option=xorjson.OPT_ENSURE_ASCII) == '"é"'.encode()

    def test_surrogate_is_rejected(self):
        with pytest.raises(xorjson.JSONEncodeError):
            xorjson.dumps("\ud800", option=xorjson.OPT_ENSURE_ASCII)


@needs_data
@pytest.mark.parametrize("fixture", ["twitter.json.xz", "github.json.xz", "citm_catalog.json.xz"])
@pytest.mark.parametrize("indent", [False, True])
@pytest.mark.parametrize("sort_keys", [False, True])
def test_fixture_matches_stdlib(fixture, indent, sort_keys):
    obj = read_fixture_obj(fixture)
    option = xorjson.OPT_ENSURE_ASCII
    if indent:
        option |= xorjson.OPT_INDENT_2
    if sort_keys:
        option |= xorjson.OPT_SORT_KEYS
    assert xorjson.dumps(obj, option=option) == stdlib_dumps(obj, indent, sort_keys)
