# Serialize

```python
def dumps(
    obj: Any,
    /,
    default: Callable[[Any], Any] | None = ...,
    option: int | None = ...,
) -> bytes: ...
```

`dumps()` serializes Python objects to JSON.

It natively serializes
`str`, `dict`, `frozendict`, `list`, `tuple`, `int`, `float`, `bool`, `None`,
`dataclasses.dataclass`, `typing.TypedDict`, `datetime.datetime`,
`datetime.date`, `datetime.time`, `uuid.UUID`, `numpy.ndarray`, and
`xorjson.Fragment` instances. It supports arbitrary types through `default`. It
serializes subclasses of `str`, `int`, `dict`, `list`,
`dataclasses.dataclass`, and `enum.Enum`. It does not serialize subclasses
of `tuple` to avoid serializing `namedtuple` objects as arrays. It does not
serialize subclasses of `float` or `frozendict` due to implementation details
in CPython. To avoid serializing subclasses, specify the
option `xorjson.OPT_PASSTHROUGH_SUBCLASS`.

The output is a `bytes` object containing UTF-8.

On CPython builds with a global interpreter lock (GIL), the GIL is held for the duration of the call.

It raises `JSONEncodeError` on an unsupported type. This exception message
describes the invalid object with the error message
`Type is not JSON serializable: ...`. To fix this, specify
`default` as described below.

It raises `JSONEncodeError` on a `str` that contains invalid UTF-8.

It raises `JSONEncodeError` on an integer that exceeds 64 bits by default or,
with `OPT_STRICT_INTEGER`, 53 bits.

It raises `JSONEncodeError` if a `dict` or `frozendict` has a key of a type
other than `str`, unless `OPT_NON_STR_KEYS` is specified.

It raises `JSONEncodeError` if the output of `default` recurses to handling by
`default` more than 254 levels deep.

It raises `JSONEncodeError` on circular references.

It raises `JSONEncodeError` if a `tzinfo` on a datetime object is
unsupported.

`JSONEncodeError` is a subclass of `TypeError`. This is for compatibility
with the standard library.

If the failure was caused by an exception in `default` then
`JSONEncodeError` chains the original exception as `__cause__`.

## default

To serialize a subclass or arbitrary types, specify `default` as a
callable that returns a supported type. `default` may be a function,
lambda, or callable class instance. To specify that a type was not
handled by `default`, raise an exception such as `TypeError`.

```python
>>> import xorjson, decimal
>>>
def default(obj):
    if isinstance(obj, decimal.Decimal):
        return str(obj)
    raise TypeError

>>> xorjson.dumps(decimal.Decimal("0.0842389659712649442845"))
JSONEncodeError: Type is not JSON serializable: decimal.Decimal
>>> xorjson.dumps(decimal.Decimal("0.0842389659712649442845"), default=default)
b'"0.0842389659712649442845"'
>>> xorjson.dumps({1, 2}, default=default)
xorjson.JSONEncodeError: Type is not JSON serializable: set
```

The `default` callable may return an object that itself
must be handled by `default` up to 254 times before an exception
is raised.

It is important that `default` raise an exception if a type cannot be handled.
Python otherwise implicitly returns `None`, which appears to the caller
like a legitimate value and is serialized:

```python
>>> import xorjson, json
>>>
def default(obj):
    if isinstance(obj, decimal.Decimal):
        return str(obj)

>>> xorjson.dumps({"set":{1, 2}}, default=default)
b'{"set":null}'
>>> json.dumps({"set":{1, 2}}, default=default)
'{"set":null}'
```

## option

To modify how data is serialized, specify `option`. Each `option` is an integer
constant in `xorjson`. To specify multiple options, mask them together, e.g.,
`option=xorjson.OPT_STRICT_INTEGER | xorjson.OPT_NAIVE_UTC`.

### OPT_APPEND_NEWLINE

Append `\n` to the output. This is a convenience and optimization for the
pattern of `dumps(...) + "\n"`. `bytes` objects are immutable and this
pattern copies the original contents.

```python
>>> import xorjson
>>> xorjson.dumps([])
b"[]"
>>> xorjson.dumps([], option=xorjson.OPT_APPEND_NEWLINE)
b"[]\n"
```

### OPT_ENSURE_ASCII

Escape every non-ASCII character in strings, and DEL (U+007F), as `\uXXXX`.
Characters above U+FFFF are written as a UTF-16 surrogate pair. This is
equivalent to `ensure_ascii=True` in the standard library, which is its
default. The output decodes to the same strings.

```python
>>> import xorjson
>>> xorjson.dumps({"你_好": "🍉"})
b'{"\xe4\xbd\xa0_\xe5\xa5\xbd":"\xf0\x9f\x8d\x89"}'
>>> xorjson.dumps({"你_好": "🍉"}, option=xorjson.OPT_ENSURE_ASCII)
b'{"\\u4f60_\\u597d":"\\ud83c\\udf49"}'
```

The contents of a `Fragment` are written as they are, without escaping.

### OPT_INDENT_2

Pretty-print output with an indent of two spaces. This is equivalent to
`indent=2` in the standard library. Pretty printing is slower and the output
larger. This option is compatible with all other options.

```python
>>> import xorjson
>>> xorjson.dumps({"a": "b", "c": {"d": True}, "e": [1, 2]})
b'{"a":"b","c":{"d":true},"e":[1,2]}'
>>> xorjson.dumps(
    {"a": "b", "c": {"d": True}, "e": [1, 2]},
    option=xorjson.OPT_INDENT_2
)
b'{\n  "a": "b",\n  "c": {\n    "d": true\n  },\n  "e": [\n    1,\n    2\n  ]\n}'
```

If displayed, the indentation and linebreaks appear like this:

```json
{
  "a": "b",
  "c": {
    "d": true
  },
  "e": [
    1,
    2
  ]
}
```

### OPT_NAIVE_UTC

Serialize `datetime.datetime` objects without a `tzinfo` as UTC. This
has no effect on `datetime.datetime` objects that have `tzinfo` set.

```python
>>> import xorjson, datetime
>>> xorjson.dumps(
        datetime.datetime(1970, 1, 1, 0, 0, 0),
    )
b'"1970-01-01T00:00:00"'
>>> xorjson.dumps(
        datetime.datetime(1970, 1, 1, 0, 0, 0),
        option=xorjson.OPT_NAIVE_UTC,
    )
b'"1970-01-01T00:00:00+00:00"'
```

### OPT_NON_STR_KEYS

Serialize `dict` and `frozendict` keys of type other than `str`. Keys of type
`str`, `int`, `float`, `bool`, `None`, `datetime.datetime`, `datetime.date`,
`datetime.time`, `enum.Enum`, and `uuid.UUID` are serialized the same way as
values. A key of any other type is serialized as the result of calling `str()`
on it. Keys that are `tuple`, `list`, `dict`, dataclass, numpy, or
`xorjson.Fragment` instances raise `JSONEncodeError`, as does a key whose
`__str__` raises. For comparison, the standard library serializes `str`, `int`,
`float`, `bool` or `None` by default. This option is slower for `str` keys than
the default.

Falling back to `str()` is specific to xorjson. `orjson` raises
`JSONEncodeError` for a key of any type not listed above.

```python
>>> import xorjson, decimal
>>> xorjson.dumps({decimal.Decimal("1.5"): 1}, option=xorjson.OPT_NON_STR_KEYS)
b'{"1.5":1}'
```

```python
>>> import xorjson, datetime, uuid
>>> xorjson.dumps(
        {uuid.UUID("7202d115-7ff3-4c81-a7c1-2a1f067b1ece"): [1, 2, 3]},
        option=xorjson.OPT_NON_STR_KEYS,
    )
b'{"7202d115-7ff3-4c81-a7c1-2a1f067b1ece":[1,2,3]}'
>>> xorjson.dumps(
        {datetime.datetime(1970, 1, 1, 0, 0, 0): [1, 2, 3]},
        option=xorjson.OPT_NON_STR_KEYS | xorjson.OPT_NAIVE_UTC,
    )
b'{"1970-01-01T00:00:00+00:00":[1,2,3]}'
```

These types are generally serialized how they would be as
values, e.g., `datetime.datetime` is still an RFC 3339 string and respects
options affecting it. The exception is that `int` serialization does not
respect `OPT_STRICT_INTEGER`.

This option has the risk of creating duplicate keys. This is because non-`str`
objects may serialize to the same `str` as an existing key, e.g.,
`{"1": true, 1: false}`. The last key to be inserted to the `dict` will be
serialized last and a JSON deserializer will presumably take the last
occurrence of a key (in the above, `false`). The first value will be lost.

This option is compatible with `xorjson.OPT_SORT_KEYS`. If sorting is used,
note the sort is unstable and will be unpredictable for duplicate keys.

```python
>>> import xorjson, datetime
>>> xorjson.dumps(
    {"other": 1, datetime.date(1970, 1, 5): 2, datetime.date(1970, 1, 3): 3},
    option=xorjson.OPT_NON_STR_KEYS | xorjson.OPT_SORT_KEYS
)
b'{"1970-01-03":3,"1970-01-05":2,"other":1}'
```

### OPT_OMIT_MICROSECONDS

Do not serialize the `microsecond` field on `datetime.datetime` and
`datetime.time` instances.

```python
>>> import xorjson, datetime
>>> xorjson.dumps(
        datetime.datetime(1970, 1, 1, 0, 0, 0, 1),
    )
b'"1970-01-01T00:00:00.000001"'
>>> xorjson.dumps(
        datetime.datetime(1970, 1, 1, 0, 0, 0, 1),
        option=xorjson.OPT_OMIT_MICROSECONDS,
    )
b'"1970-01-01T00:00:00"'
```

### OPT_PASSTHROUGH_DATACLASS

Passthrough `dataclasses.dataclass` instances to `default`. This allows
customizing their output but is much slower.

```python
>>> import xorjson, dataclasses
>>>
@dataclasses.dataclass
class User:
    id: str
    name: str
    password: str

def default(obj):
    if isinstance(obj, User):
        return {"id": obj.id, "name": obj.name}
    raise TypeError

>>> xorjson.dumps(User("3b1", "asd", "zxc"))
b'{"id":"3b1","name":"asd","password":"zxc"}'
>>> xorjson.dumps(User("3b1", "asd", "zxc"), option=xorjson.OPT_PASSTHROUGH_DATACLASS)
TypeError: Type is not JSON serializable: User
>>> xorjson.dumps(
        User("3b1", "asd", "zxc"),
        option=xorjson.OPT_PASSTHROUGH_DATACLASS,
        default=default,
    )
b'{"id":"3b1","name":"asd"}'
```

### OPT_PASSTHROUGH_DATETIME

Passthrough `datetime.datetime`, `datetime.date`, and `datetime.time` instances
to `default`. This allows serializing datetimes to a custom format, e.g.,
HTTP dates:

```python
>>> import xorjson, datetime
>>>
def default(obj):
    if isinstance(obj, datetime.datetime):
        return obj.strftime("%a, %d %b %Y %H:%M:%S GMT")
    raise TypeError

>>> xorjson.dumps({"created_at": datetime.datetime(1970, 1, 1)})
b'{"created_at":"1970-01-01T00:00:00"}'
>>> xorjson.dumps({"created_at": datetime.datetime(1970, 1, 1)}, option=xorjson.OPT_PASSTHROUGH_DATETIME)
TypeError: Type is not JSON serializable: datetime.datetime
>>> xorjson.dumps(
        {"created_at": datetime.datetime(1970, 1, 1)},
        option=xorjson.OPT_PASSTHROUGH_DATETIME,
        default=default,
    )
b'{"created_at":"Thu, 01 Jan 1970 00:00:00 GMT"}'
```

This does not affect datetimes in `dict` or `frozendict` keys if using `OPT_NON_STR_KEYS`.

### OPT_PASSTHROUGH_SUBCLASS

Passthrough subclasses of builtin types to `default`.

```python
>>> import xorjson
>>>
class Secret(str):
    pass

def default(obj):
    if isinstance(obj, Secret):
        return "******"
    raise TypeError

>>> xorjson.dumps(Secret("zxc"))
b'"zxc"'
>>> xorjson.dumps(Secret("zxc"), option=xorjson.OPT_PASSTHROUGH_SUBCLASS)
TypeError: Type is not JSON serializable: Secret
>>> xorjson.dumps(Secret("zxc"), option=xorjson.OPT_PASSTHROUGH_SUBCLASS, default=default)
b'"******"'
```

This does not affect serializing subclasses as `dict` or `frozendict` keys
if using `OPT_NON_STR_KEYS`.

### OPT_SERIALIZE_DATACLASS

This is deprecated and has no effect in version 3. In version 2 this was
required to serialize `dataclasses.dataclass` instances. For more, see
[dataclass](types.md).

### OPT_SERIALIZE_NUMPY

Serialize `numpy.ndarray` instances. For more, see
[numpy](types.md).

### OPT_SERIALIZE_UUID

This is deprecated and has no effect in version 3. In version 2 this was
required to serialize `uuid.UUID` instances. For more, see
[UUID](types.md).

### OPT_SORT_KEYS

Serialize `dict` and `frozendict` keys in sorted order. The default is
to serialize in an unspecified order. This is equivalent
to `sort_keys=True` in the standard library.

This can be used to ensure the order is deterministic for hashing or tests.
It has a substantial performance penalty and is not recommended in general.

```python
>>> import xorjson
>>> xorjson.dumps({"b": 1, "c": 2, "a": 3})
b'{"b":1,"c":2,"a":3}'
>>> xorjson.dumps({"b": 1, "c": 2, "a": 3}, option=xorjson.OPT_SORT_KEYS)
b'{"a":3,"b":1,"c":2}'
```

The sorting is not collation/locale-aware:

```python
>>> import xorjson
>>> xorjson.dumps({"a": 1, "ä": 2, "A": 3}, option=xorjson.OPT_SORT_KEYS)
b'{"A":3,"a":1,"\xc3\xa4":2}'
```

This is the same sorting behavior as the standard library.

`dataclass` also serialize as maps but this has no effect on them.

### OPT_STRICT_INTEGER

Enforce 53-bit limit on integers. The limit is otherwise 64 bits, the same as
the Python standard library. For more, see [int](types.md).

### OPT_UTC_Z

Serialize a UTC timezone on `datetime.datetime` instances as `Z` instead
of `+00:00`.

```python
>>> import xorjson, datetime, zoneinfo
>>> xorjson.dumps(
        datetime.datetime(1970, 1, 1, 0, 0, 0, tzinfo=zoneinfo.ZoneInfo("UTC")),
    )
b'"1970-01-01T00:00:00+00:00"'
>>> xorjson.dumps(
        datetime.datetime(1970, 1, 1, 0, 0, 0, tzinfo=zoneinfo.ZoneInfo("UTC")),
        option=xorjson.OPT_UTC_Z
    )
b'"1970-01-01T00:00:00Z"'
```

## Fragment

`xorjson.Fragment` includes already-serialized JSON in a document. This is an
efficient way to include JSON blobs from a cache, JSONB field, or separately
serialized object without first deserializing to Python objects via `loads()`.

```python
>>> import xorjson
>>> xorjson.dumps({"key": "zxc", "data": xorjson.Fragment(b'{"a": "b", "c": 1}')})
b'{"key":"zxc","data":{"a": "b", "c": 1}}'
```

It does no reformatting: `xorjson.OPT_INDENT_2` will not affect a
compact blob nor will a pretty-printed JSON blob be rewritten as compact.

The input must be `bytes` or `str` and given as a positional argument.

This raises `xorjson.JSONEncodeError` if a `str` is given and the input is
not valid UTF-8. It otherwise does no validation and it is possible to
write invalid JSON. This does not escape characters. The implementation is
tested to not crash if given invalid strings or invalid JSON.
