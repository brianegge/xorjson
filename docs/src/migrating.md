# Migrating

## From orjson

xorjson has the same functions, options, and exceptions as `orjson` 3.13, so
most code only needs a different import:

```python
import xorjson as orjson
```

The differences that can change behavior are:

- With `OPT_NON_STR_KEYS`, a key of an unrecognized type is serialized as the
  result of calling `str()` on it. `orjson` raises `JSONEncodeError` instead. See
  [Serialize](serialize.md) for the full list of key types.
- `xorjson.JSONEncodeError` and `xorjson.JSONDecodeError` are separate classes
  from the `orjson` exceptions. Code that catches `orjson.JSONDecodeError` will not
  catch errors raised by xorjson, although catching `ValueError` or `TypeError`
  works for both.
- Wheels are published for fewer platforms. See [Building from source](building.md)
  for other platforms.

## From the standard library

The largest difference is that `xorjson.dumps` returns `bytes` and `json.dumps`
returns a `str`.

Users with `dict` objects using non-`str` keys should specify
`option=xorjson.OPT_NON_STR_KEYS`.

`sort_keys` is replaced by `option=xorjson.OPT_SORT_KEYS`.

`indent` is replaced by `option=xorjson.OPT_INDENT_2` and other levels of
indentation are not supported.

`ensure_ascii=True` is replaced by `option=xorjson.OPT_ENSURE_ASCII`. Without
it, strings are written as UTF-8, as with `ensure_ascii=False`.

## From orjson version 2

Version 3 serializes more types than version 2. Subclasses of `str`, `int`, `dict`,
and `list` are serialized. This is faster and more similar to the standard library.
It can be disabled with `xorjson.OPT_PASSTHROUGH_SUBCLASS`. `dataclasses.dataclass`
instances are serialized by default and cannot be customized in a `default`
function unless `option=xorjson.OPT_PASSTHROUGH_DATACLASS` is specified.
`uuid.UUID` instances are serialized by default. For any type that is serialized
natively, implementations in a `default` function and options enabling them can be
removed but do not need to be. Deserialization did not change.
