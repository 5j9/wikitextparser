from pytest import mark

from wikitextparser import Template


def test_rm_dup_args_safe() -> None:
    # Don't remove duplicate positional args in different positions
    s = '{{cite|{{t1}}|{{t1}}}}'
    t = Template(s)
    t.rm_dup_args_safe()
    assert s == t.string
    # Don't remove duplicate args if they have different values
    s = '{{template|year=9999|year=2000}}'
    t = Template(s)
    t.rm_dup_args_safe()
    assert s == t.string
    # Detect positional and keyword duplicates
    t = Template('{{t|1=|}}')
    t.rm_dup_args_safe()
    assert '{{t|}}' == t.string
    # Detect same-name same-value.
    # It's OK to ignore whitespace in positional arguments.
    t = Template('{{t|n=v|  n=v  }}')
    t.rm_dup_args_safe()
    assert '{{t|  n=v  }}' == t.string
    # It's not OK to ignore whitespace in positional arguments.
    t = Template('{{t| v |1=v}}')
    t.rm_dup_args_safe()
    assert '{{t| v |1=v}}' == t.string
    # Removing a positional argument affects the name of later ones.
    t = Template('{{t|1=|||}}')
    t.rm_dup_args_safe()
    assert '{{t|||}}' == t.string
    # Triple duplicates
    t = Template('{{t|1=v|v|1=v}}')
    t.rm_dup_args_safe()
    assert '{{t|v}}' == t.string
    # If the last duplicate has a different value, still remove of the
    # first two
    t = Template('{{t|1=v|v|1=u}}')
    t.rm_dup_args_safe()
    assert '{{t|v|1=u}}' == t.string
    # tag
    # Remove safe duplicates even if tag option is activated
    t = Template('{{t|1=v|v|1=v}}')
    t.rm_dup_args_safe(tag='<!-- dup -->')
    assert '{{t|v}}' == t.string
    # Tag even if one of the duplicate values is different.
    t = Template('{{t|1=v|v|1=u}}')
    t.rm_dup_args_safe(tag='<!-- dup -->')
    assert '{{t|v<!-- dup -->|1=u}}' == t.string
    # Duplicate argument's value is empty
    t = Template('{{t|b|1=c|1=}}')
    t.rm_dup_args_safe()
    assert '{{t|b|1=c}}' == t.string
    # Do not shift positional arguments
    t = Template('{{t|v|v|1=v}}')
    t.rm_dup_args_safe()
    assert t.string == '{{t|v|v}}'
    t = Template('{{t||v|1=}}')
    t.rm_dup_args_safe()
    assert t.string == '{{t||v}}'
    t = Template('{{t|u|v||1=u|2=v|3=w|3=y}}')
    t.rm_dup_args_safe()
    assert '{{t|u|v|3=w|3=y}}' == t.string
    t = Template('{{t|3=y|u|v|}}')
    t.rm_dup_args_safe()
    assert '{{t|3=y|u|v}}' == t.string


def test_rm_dup_args_safe_cached_arguments() -> None:
    t = Template('{{t|a=1|a=1|b=2}}')

    # Populate the arguments cache before mutating through the method.
    arguments = t.arguments
    assert len(arguments) == 3

    t.rm_dup_args_safe()

    assert '{{t|a=1|b=2}}' == t.string
    assert [arg.string for arg in t.arguments] == ['|a=1', '|b=2']


def test_rm_dup_args_safe_after_argument_mutation() -> None:
    t = Template('{{t|a=1|a=2}}')

    # Populate the cache, then mutate through an Argument.
    arguments = t.arguments
    arguments[1].value = '1'

    t.rm_dup_args_safe()

    assert '{{t|a=1}}' == t.string
    assert len(t.arguments) == 1


def test_rm_dup_args_safe_idempotent() -> None:
    t = Template('{{t|a=1|a=1|b=2|b=}}')

    t.rm_dup_args_safe()
    first_result = t.string

    t.rm_dup_args_safe()

    assert first_result == '{{t|a=1|b=2}}'
    assert first_result == t.string


def test_rm_dup_args_safe_multiple_values_and_empty() -> None:
    t = Template('{{t|a=1|a=|a=2|a=1|a=}}')

    t.rm_dup_args_safe()

    assert '{{t|a=2|a=1}}' == t.string


def test_rm_dup_args_safe_multiple_duplicate_groups_with_tag() -> None:
    t = Template('{{t|a=1|a=2|a=1|b=3|b=4|b=3}}')

    t.rm_dup_args_safe(tag='<!-- dup -->')

    assert '{{t|a=2<!-- dup -->|a=1|b=4<!-- dup -->|b=3}}' == t.string


def test_arguments_after_rm_dup_args_safe() -> None:
    t = Template('{{t|a=1|a=1}}')

    arguments = t.arguments
    assert t.arguments is not arguments
    assert len(arguments) == 2

    t.rm_dup_args_safe()

    new_arguments = t.arguments
    assert new_arguments is not arguments
    assert len(new_arguments) == 1
    assert new_arguments[0].string == '|a=1'


def test_rm_dup_args_safe_whitespace_only_positional_value() -> None:
    t = Template('{{t|a=1|   |1=1}}')

    t.rm_dup_args_safe()

    # The positional "   " is not an empty value.
    assert '{{t|a=1|   |1=1}}' == t.string


def test_arguments_cache_is_invalidated_by_argument_string_mutation() -> None:
    t = Template('{{t|a=1|b=2}}')
    arguments = t.arguments

    arguments[0].string = '|x=1|y=2'

    new_arguments = t.arguments

    assert new_arguments is not arguments
    assert [arg.string for arg in new_arguments] == [
        '|x=1',
        '|y=2',
        '|b=2',
    ]


def test_rm_dup_args_safe_tag_empty_lastarg_duplicate_survivor() -> None:
    # Case 5: last arg is empty; the other two are identical.
    # One survives, untagged (sole survivor).
    t = Template('{{t|a=1|a=1|a=}}')
    t.rm_dup_args_safe(tag='<!-- dup -->')
    assert t.string == '{{t|a=1}}'


def test_rm_dup_args_safe_tag_not_idempotent() -> None:
    t = Template('{{t|a=1|a=2|a=1}}')
    t.rm_dup_args_safe(tag='X')
    assert t.string == '{{t|a=2X|a=1}}'
    t.rm_dup_args_safe(tag='X')
    assert t.string == '{{t|a=2X|a=1}}'


def test_dont_change_arg1_value_from_x_to_y() -> None:
    t = Template('{{t|x|1=y|1=x}}')
    t.rm_dup_args_safe()
    assert t.string == '{{t|1=y|1=x}}'
    t = Template('{{t|x|y|1=y|1=x}}')
    t.rm_dup_args_safe()
    assert t.string == '{{t|x|y|1=y|1=x}}'


@mark.xfail(
    reason='rm_dup_args_safe leaves a redundant |x in '
    '{{t|x|y|1=y|1=x}}. The ideal {{t|2=y|1=y|1=x}} requires '
    'renaming |y to |2=y after removing |x.'
)
def test_rm_dup_args_safe_redundant_key_after_positional() -> None:
    t = Template('{{t|x|y|1=y|1=x}}')
    t.rm_dup_args_safe()
    assert t.string == '{{t|2=y|1=y|1=x}}'


@mark.parametrize(
    ('s', 'expected'),
    [
        ('{{t|1=x|1=x|x}}', '{{t|x}}'),
        ('{{t|x|1=x|1=x}}', '{{t|x}}'),
        ('{{t|2=x|2=x||x}}', '{{t||x}}'),
    ],
)
def test_with_positional_and_keyword_duplicates(s: str, expected: str) -> None:
    t = Template(s)
    t.rm_dup_args_safe()
    assert t.string == expected


def test_empty_duplicate_keyword_before_another_duplicate() -> None:
    t = Template('{{t|a=1|a=1|a=}}')
    t.rm_dup_args_safe()
    assert t.string == '{{t|a=1}}'
