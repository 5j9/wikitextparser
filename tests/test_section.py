from pytest import raises

from wikitextparser import Section


def test_level6() -> None:
    s = Section('====== == ======\n')
    assert 6 == s.level
    assert ' == ' == s.title


def test_nolevel7() -> None:
    s = Section('======= h6 =======\n')
    assert 6 == s.level
    assert '= h6 =' == s.title


def test_unbalanced_equalsigns_in_title() -> None:
    s = Section('====== ==   \n')
    assert 2 == s.level
    assert '==== ' == s.title

    s = Section('== ======   \n')
    assert 2 == s.level
    assert ' ====' == s.title

    s = Section('========  \n')
    assert 3 == s.level
    assert '==' == s.title


def test_leadsection() -> None:
    s = Section('lead text. \n== section ==\ntext.')
    assert 0 == s.level
    assert s.title is None


def test_set_title() -> None:
    s = Section('== section ==\ntext.')
    s.title = ' newtitle '
    assert ' newtitle ' == s.title


def test_del_title() -> None:
    s = Section('== section ==\ntext.')
    del s.title
    assert 'text.' == s.string
    assert s.title is None
    del s.title  # no change, no exception


def test_lead_set_title() -> None:
    s = Section('lead text')
    with raises(RuntimeError) as e:
        s.title = ' newtitle '
    assert (
        str(e.value)
        == "Can't set title for a lead section. Try adding it to contents."
    )


def test_set_contents() -> None:
    s = Section('== title ==\ntext.')
    s.contents = ' newcontents '
    assert ' newcontents ' == s.contents


def test_set_lead_contents() -> None:
    s = Section('lead')
    s.contents = 'newlead'
    assert 'newlead' == s.string


def test_set_level() -> None:
    s = Section('=== t ===\ntext')
    s.level = 2
    assert '== t ==\ntext' == s.string


def test_decrease_level_by_more_than_one() -> None:
    s = Section('==== t ====\ntext')
    s.level = 1
    assert '= t =\ntext' == s.string


def test_set_level_with_carriage_return() -> None:
    s = Section('=== t ===\r\ntext')
    s.level = 2
    assert '== t ==\r\ntext' == s.string


def test_template_at_the_start() -> None:
    ts = Section('{{t}}').templates
    assert ts[0].string == '{{t}}'


def test_section_heading_tabs() -> None:
    s = Section('=\tt\t=\t')
    assert s.string == '=\tt\t=\t'
    assert s.title == '\tt\t'
    assert s.contents == ''


def test_trailing_space_setter() -> None:
    s = Section('=t= \no')
    s.contents = 'n'
    assert '=t= \nn' == s.string


def test_setting_lead_section_contents() -> None:
    s = Section('a\nb')
    s.contents = 'c'
    assert 'c' == s.string


def test_level_setter_does_not_overwrite_title() -> None:
    s = Section('={{t}}=\nb')
    t = s.templates[0]
    s.level = 1  # testing for no effect
    s.level = 2
    assert '=={{t}}==\nb' == s.string
    assert '{{t}}' == t.string


def test_title_after_changing_level() -> None:  # 135
    s = Section('=t=\nb')
    s.level += 2
    assert s.title == 't'
