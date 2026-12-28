(function (global) {
  'use strict';

  var LANGUAGES = [
    { id: 'py', label: 'Python' },
    { id: 'ts', label: 'TypeScript' },
    { id: 'rs', label: 'Rust' },
    { id: 'c', label: 'C' },
    { id: 'cpp', label: 'C++' },
    { id: 'go', label: 'Go' },
    { id: 'diff', label: 'Diff' }
  ];

  // Token tuple: [kind, text] or plain string (neutral text)
  // Kinds: kw, dec, fn, prop, op, type, str, num, esc, builtin, err, param, comment, bold
  var CODE_AST = {
    py: {
      activeLine: 13,
      lines: [
        [['kw', 'import'], ' re'],
        [['kw', 'from'], ' dataclasses ', ['kw', 'import'], ' ', ['fn', 'dataclass']],
        [],
        [['num', 'MAX_COUNT'], ' ', ['op', '='], ' ', ['num', '128']],
        [['num', 'TOKEN_RE'], ' ', ['op', '='], ' re', ['op', '.'], ['fn', 'compile'], ['op', '('], ['esc', 'r"^[a-z]+_[0-9]+$"'], ['op', ')']],
        [],
        [['dec', '@dataclass']],
        [['kw', 'class'], ' ', ['type', 'Sample'], ['op', ':']],
        ['    ', ['comment', '# Validate and scale incoming counts']],
        ['    ', ['prop', 'name'], ['op', ':'], ' ', ['type', 'str']],
        ['    ', ['prop', 'active'], ['op', ':'], ' ', ['type', 'bool'], ' ', ['op', '='], ' ', ['num', 'True']],
        [],
        ['    ', ['kw', 'def'], ' ', ['fn', 'format'], ['op', '('], ['builtin', 'self'], ['op', ','], ' ', ['param', 'count'], ['op', ':'], ' ', ['type', 'int'], ['op', ','], ' ', ['param', 'scale'], ['op', ':'], ' ', ['type', 'float'], ' ', ['op', '='], ' ', ['num', '1.5'], ['op', ')'], ' ', ['op', '->'], ' ', ['type', 'str'], ['op', ':']],
        ['        ', ['kw', 'if'], ' ', ['param', 'count'], ' ', ['op', '<='], ' ', ['num', '0'], ' ', ['kw', 'or'], ' ', ['param', 'count'], ' ', ['op', '>'], ' ', ['num', 'MAX_COUNT'], ['op', ':']],
        ['            ', ['kw', 'raise'], ' ', ['err', 'ValueError'], ['op', '('], ['str', '"count out of range'], ['esc', '\\n'], ['str', '"'], ['op', ')']],
        ['        total ', ['op', '='], ' ', ['param', 'count'], ' ', ['op', '*'], ' ', ['param', 'scale']],
        ['        ', ['kw', 'return'], ' ', ['str', 'f"'], ['esc', '{'], ['builtin', 'self'], ['op', '.'], ['prop', 'name'], ['esc', '}'], ['str', ': '], ['esc', '{'], 'total', ['esc', '}'], ['str', '"']]
      ]
    },
    ts: {
      activeLine: 13,
      lines: [
        [['comment', '// Bounded list with strict label checks']],
        [['kw', 'const'], ' ', ['num', 'LIMIT'], ' ', ['op', '='], ' ', ['num', '64'], ['op', ';']],
        [['kw', 'const'], ' ', ['num', 'PATTERN'], ' ', ['op', '='], ' ', ['esc', '/^[a-z]+\\d+$/i'], ['op', ';']],
        [],
        [['kw', 'export interface'], ' ', ['type', 'Entry'], ' ', ['op', '{']],
        ['  ', ['prop', 'label'], ['op', ':'], ' ', ['type', 'string'], ['op', ';']],
        ['  ', ['prop', 'value'], ['op', ':'], ' ', ['type', 'number'], ['op', ';']],
        [['op', '}']],
        [],
        [['kw', 'export class'], ' ', ['type', 'Holder'], ' ', ['op', '{']],
        ['  ', ['kw', 'private'], ' ', ['prop', 'items'], ['op', ':'], ' ', ['type', 'Entry'], ['op', '[]'], ' ', ['op', '='], ' ', ['op', '[]'], ['op', ';']],
        [],
        ['  ', ['fn', 'add'], ['op', '('], ['param', 'entry'], ['op', ':'], ' ', ['type', 'Entry'], ['op', ','], ' ', ['param', 'strict'], ' ', ['op', '='], ' ', ['num', 'true'], ['op', ')'], ['op', ':'], ' ', ['type', 'number'], ' ', ['op', '{']],
        ['    ', ['kw', 'if'], ' ', ['op', '('], ['param', 'strict'], ' ', ['op', '&&'], ' ', ['op', '!'], ['num', 'PATTERN'], ['op', '.'], ['fn', 'test'], ['op', '('], ['param', 'entry'], ['op', '.'], ['prop', 'label'], ['op', ')'], ['op', ')'], ' ', ['op', '{']],
        ['      ', ['kw', 'throw new'], ' ', ['err', 'Error'], ['op', '('], ['str', '`invalid: '], ['esc', '${'], ['param', 'entry'], ['op', '.'], ['prop', 'label'], ['esc', '}'], ['esc', '\\n'], ['str', '`'], ['op', ')'], ['op', ';']],
        ['    ', ['op', '}']],
        ['    ', ['kw', 'return'], ' ', ['builtin', 'this'], ['op', '.'], ['prop', 'items'], ['op', '.'], ['fn', 'push'], ['op', '('], ['param', 'entry'], ['op', ')'], ' ', ['op', '%'], ' ', ['num', 'LIMIT'], ['op', ';']],
        ['  ', ['op', '}']],
        [['op', '}']]
      ]
    },
    rs: {
      activeLine: 9,
      lines: [
        [['comment', '// Increment a borrowed counter by a non-zero delta']],
        [['dec', '#[derive(Debug, Clone)]']],
        [['kw', 'pub struct'], ' ', ['type', 'Item'], ['op', '<'], ['dec', "'a"], ['op', '>'], ' ', ['op', '{']],
        ['    ', ['prop', 'tag'], ['op', ':'], ' ', ['op', '&'], ['dec', "'a"], ' ', ['type', 'str'], ['op', ',']],
        ['    ', ['prop', 'count'], ['op', ':'], ' ', ['type', 'usize'], ['op', ',']],
        [['op', '}']],
        [],
        [['kw', 'impl'], ['op', '<'], ['dec', "'a"], ['op', '>'], ' ', ['type', 'Item'], ['op', '<'], ['dec', "'a"], ['op', '>'], ' ', ['op', '{']],
        ['    ', ['kw', 'pub fn'], ' ', ['fn', 'step'], ['op', '('], ['op', '&'], ['kw', 'mut'], ' ', ['builtin', 'self'], ['op', ','], ' ', ['param', 'delta'], ['op', ':'], ' ', ['type', 'usize'], ['op', ')'], ' ', ['op', '->'], ' ', ['type', 'Result'], ['op', '<'], ['type', 'usize'], ['op', ','], ' ', ['op', '&'], ['dec', "'static"], ' ', ['type', 'str'], ['op', '>'], ' ', ['op', '{']],
        ['        ', ['kw', 'if'], ' ', ['param', 'delta'], ' ', ['op', '=='], ' ', ['num', '0'], ' ', ['op', '{']],
        ['            ', ['kw', 'return'], ' ', ['err', 'Err'], ['op', '('], ['str', '"delta is zero'], ['esc', '\\n'], ['str', '"'], ['op', ')'], ['op', ';']],
        ['        ', ['op', '}']],
        ['        ', ['builtin', 'self'], ['op', '.'], ['prop', 'count'], ' ', ['op', '+='], ' ', ['param', 'delta'], ['op', ';']],
        ['        ', ['dec', 'println!'], ['op', '('], ['str', '"'], ['esc', '{}'], ['str', ' = '], ['esc', '{}'], ['str', '"'], ['op', ','], ' ', ['builtin', 'self'], ['op', '.'], ['prop', 'tag'], ['op', ','], ' ', ['builtin', 'self'], ['op', '.'], ['prop', 'count'], ['op', ')'], ['op', ';']],
        ['        ', ['type', 'Ok'], ['op', '('], ['builtin', 'self'], ['op', '.'], ['prop', 'count'], ['op', ')']],
        ['    ', ['op', '}']],
        [['op', '}']]
      ]
    },
    c: {
      activeLine: 11,
      lines: [
        [['dec', '#include'], ' ', ['str', '<stdint.h>']],
        [['dec', '#include'], ' ', ['str', '<stdio.h>']],
        [['dec', '#define'], ' ', ['num', 'MAX_ITEMS'], ' ', ['num', '64']],
        [],
        [['comment', '/* Print record metadata within the configured limit */']],
        [['kw', 'typedef struct'], ' ', ['op', '{']],
        ['    ', ['type', 'uint32_t'], ' ', ['prop', 'id'], ['op', ';']],
        ['    ', ['type', 'size_t'], ' ', ['prop', 'length'], ['op', ';']],
        [['op', '}'], ' ', ['type', 'Record'], ['op', ';']],
        [],
        [['type', 'int'], ' ', ['fn', 'inspect'], ['op', '('], ['kw', 'const'], ' ', ['type', 'Record'], ' ', ['op', '*'], ['param', 'rec'], ['op', ','], ' ', ['type', 'size_t'], ' ', ['param', 'limit'], ['op', ')'], ' ', ['op', '{']],
        ['    ', ['kw', 'if'], ' ', ['op', '('], ['param', 'rec'], ' ', ['op', '=='], ' ', ['num', 'NULL'], ' ', ['op', '||'], ' ', ['param', 'limit'], ' ', ['op', '>'], ' ', ['num', 'MAX_ITEMS'], ['op', ')'], ' ', ['op', '{']],
        ['        ', ['kw', 'return'], ' ', ['op', '-'], ['num', '1'], ['op', ';']],
        ['    ', ['op', '}']],
        ['    ', ['fn', 'printf'], ['op', '('], ['str', '"id='], ['esc', '%u'], ['str', ' len='], ['esc', '%zu\\n'], ['str', '"'], ['op', ','], ' ', ['param', 'rec'], ['op', '->'], ['prop', 'id'], ['op', ','], ' ', ['param', 'rec'], ['op', '->'], ['prop', 'length'], ['op', ')'], ['op', ';']],
        ['    ', ['kw', 'return'], ' ', ['num', '0'], ['op', ';']],
        [['op', '}']]
      ]
    },
    cpp: {
      activeLine: 11,
      lines: [
        [['dec', '#include'], ' ', ['str', '<stdexcept>']],
        [['dec', '#include'], ' ', ['str', '<string>']],
        [],
        [['kw', 'namespace'], ' ', ['type', 'sample'], ' ', ['op', '{']],
        [['kw', 'constexpr'], ' ', ['type', 'int'], ' ', ['num', 'kLimit'], ' ', ['op', '='], ' ', ['num', '32'], ['op', ';']],
        [],
        [['kw', 'class'], ' ', ['type', 'Counter'], ' ', ['op', '{']],
        ['  ', ['type', 'int'], ' ', ['prop', 'value_'], ' ', ['op', '='], ' ', ['num', '0'], ['op', ';']],
        [['kw', 'public'], ['op', ':']],
        ['  ', ['comment', '// Reject negative steps or increments above kLimit']],
        ['  ', ['type', 'int'], ' ', ['fn', 'add'], ['op', '('], ['type', 'int'], ' ', ['param', 'step'], ['op', ','], ' ', ['kw', 'const'], ' ', ['type', 'std'], ['op', '::'], ['type', 'string'], ' ', ['op', '&'], ['param', 'tag'], ['op', ')'], ' ', ['op', '{']],
        ['    ', ['kw', 'if'], ' ', ['op', '('], ['param', 'step'], ' ', ['op', '<'], ' ', ['num', '0'], ' ', ['op', '||'], ' ', ['param', 'step'], ' ', ['op', '>'], ' ', ['num', 'kLimit'], ['op', ')'], ' ', ['op', '{']],
        ['      ', ['kw', 'throw'], ' ', ['type', 'std'], ['op', '::'], ['err', 'out_of_range'], ['op', '('], ['param', 'tag'], ' ', ['op', '+'], ' ', ['str', '": invalid'], ['esc', '\\n'], ['str', '"'], ['op', ')'], ['op', ';']],
        ['    ', ['op', '}']],
        ['    ', ['builtin', 'this'], ['op', '->'], ['prop', 'value_'], ' ', ['op', '+='], ' ', ['param', 'step'], ['op', ';']],
        ['    ', ['kw', 'return'], ' ', ['builtin', 'this'], ['op', '->'], ['prop', 'value_'], ['op', ';']],
        ['  ', ['op', '}']],
        [['op', '};']],
        [['op', '}']]
      ]
    },
    go: {
      activeLine: 11,
      lines: [
        [['kw', 'package'], ' sample'],
        [],
        [['kw', 'import'], ' ', ['str', '"fmt"']],
        [],
        [['comment', '// Entry tracks a named count that cannot decrease']],
        [['kw', 'type'], ' ', ['type', 'Entry'], ' ', ['kw', 'struct'], ' ', ['op', '{']],
        ['    ', ['prop', 'Name'], '  ', ['type', 'string']],
        ['    ', ['prop', 'Count'], ' ', ['type', 'int']],
        [['op', '}']],
        [],
        [['kw', 'func'], ' ', ['op', '('], ['builtin', 'e'], ' ', ['op', '*'], ['type', 'Entry'], ['op', ')'], ' ', ['fn', 'Apply'], ['op', '('], ['param', 'delta'], ' ', ['type', 'int'], ['op', ')'], ' ', ['type', 'error'], ' ', ['op', '{']],
        ['    ', ['kw', 'if'], ' ', ['param', 'delta'], ' ', ['op', '<'], ' ', ['num', '0'], ' ', ['op', '{']],
        ['        ', ['kw', 'return'], ' fmt', ['op', '.'], ['fn', 'Errorf'], ['op', '('], ['str', '"invalid delta: '], ['esc', '%d\\n'], ['str', '"'], ['op', ','], ' ', ['param', 'delta'], ['op', ')']],
        ['    ', ['op', '}']],
        ['    ', ['builtin', 'e'], ['op', '.'], ['prop', 'Count'], ' ', ['op', '+='], ' ', ['param', 'delta']],
        ['    ', ['kw', 'return'], ' ', ['num', 'nil']],
        [['op', '}']]
      ]
    },
    diff: {
      activeLine: 0,
      lines: [
        [['bold', 'diff --git a/sample.py b/sample.py']],
        [['comment', 'index 4a81f02..9c3e118 100644']],
        [['err', '--- a/sample.py']],
        [['str', '+++ b/sample.py']],
        [['num', '@@ -10,6 +10,8 @@ def format(self, count: int) -> str:']],
        ['     if count <= 0:'],
        ['         raise ValueError("invalid")'],
        [['err', '-    result = count * 1.0']],
        [['err', '-    return str(result)']],
        [['str', '+    if count > MAX_COUNT:']],
        [['str', '+        raise ValueError("out of range")']],
        [['str', '+    total = count * scale']],
        [['str', '+    return f"{self.name}: {total}"']],
        [],
        [' def reset(self) -> None:'],
        ['     self.active = False']
      ]
    }
  };

  function escHtml(str) {
    return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  }

  var CSS_VAR_MAP = {
    kw: 'var(--albedo-amethyst)',
    dec: 'var(--albedo-violet)',
    fn: 'var(--albedo-gold)',
    prop: 'var(--albedo-sapphire)',
    op: 'var(--albedo-subtext0)',
    type: 'var(--albedo-teal)',
    str: 'var(--albedo-sage)',
    num: 'var(--albedo-amber)',
    esc: 'var(--albedo-copper)',
    builtin: 'var(--albedo-rose)',
    err: 'var(--albedo-crimson)',
    param: 'var(--albedo-maroon)',
    comment: 'var(--albedo-overlay2)',
    bold: 'var(--albedo-text)'
  };

  function themeColorForKind(t, kind) {
    if (!t) return CSS_VAR_MAP[kind] || 'var(--albedo-text)';
    switch (kind) {
      case 'kw': return t.keyword;
      case 'dec': return t.decorator;
      case 'fn': return t.fn;
      case 'prop': return t.prop || t.fn;
      case 'op': return t.op;
      case 'type': return t.type;
      case 'str': return t.string;
      case 'num': return t.number;
      case 'esc': return t.escape;
      case 'builtin': return t.builtin;
      case 'err': return t.error;
      case 'param': return t.param;
      case 'comment': return t.comment;
      case 'bold': return t.text;
      default: return t.text;
    }
  }

  function styleForKind(kind) {
    if (kind === 'comment' || kind === 'param' || kind === 'builtin') return 'font-style:italic;';
    if (kind === 'bold') return 'font-weight:600;';
    return '';
  }

  function renderCode(langId, themeObj) {
    var spec = CODE_AST[langId];
    if (!spec) return '';
    var activeLnColor = themeObj ? (themeObj.lnActive || themeObj.accent) : null;
    var out = [];
    for (var i = 0; i < spec.lines.length; i++) {
      var lineNo = i + 1;
      var isActive = lineNo === spec.activeLine;
      var tokens = spec.lines[i];
      var lnHtml = themeObj
        ? '<span class="ln" style="color:' + (isActive ? activeLnColor : themeObj.ln) + ';' + (isActive ? 'font-weight:600;' : '') + '">' + lineNo + '</span>'
        : '<span class="ln' + (isActive ? ' ln-active' : '') + '">' + lineNo + '</span>';
      var body = '';
      for (var j = 0; j < tokens.length; j++) {
        var tok = tokens[j];
        if (typeof tok === 'string') {
          body += escHtml(tok);
        } else {
          var kind = tok[0];
          var txt = escHtml(tok[1]);
          var col = themeColorForKind(themeObj, kind);
          var extra = styleForKind(kind);
          body += '<span style="color:' + col + ';' + extra + '">' + txt + '</span>';
        }
      }
      if (isActive) {
        var hlStyle = themeObj ? ' style="background:' + themeObj.surface0 + ';"' : '';
        out.push('<span class="line-hl"' + hlStyle + '>' + lnHtml + body + '</span>');
      } else {
        var nextIsActive = (lineNo + 1) === spec.activeLine;
        out.push(lnHtml + body + (i < spec.lines.length - 1 && !nextIsActive ? '\n' : ''));
      }
    }
    return out.join('');
  }

  function renderShell(themeObj) {
    var cMag, cBMag, cCyan, cDim, cYellow, cGreen, cRed, cBRed, cBlue, cCur;
    if (!themeObj) {
      cMag = 'var(--albedo-ansi-5)';
      cBMag = 'var(--albedo-ansi-13)';
      cCyan = 'var(--albedo-ansi-6)';
      cDim = 'var(--albedo-ansi-8)';
      cYellow = 'var(--albedo-ansi-3)';
      cGreen = 'var(--albedo-ansi-2)';
      cRed = 'var(--albedo-ansi-1)';
      cBRed = 'var(--albedo-ansi-9)';
      cBlue = 'var(--albedo-ansi-4)';
      cCur = 'var(--albedo-rose)';
    } else {
      var a = themeObj.ansi;
      cMag = a ? a[5] : themeObj.accent;
      cBMag = a ? a[13] : themeObj.accent;
      cCyan = a ? a[6] : themeObj.type;
      cDim = a ? a[8] : themeObj.comment;
      cYellow = a ? a[3] : themeObj.number;
      cGreen = a ? a[2] : themeObj.string;
      cRed = a ? a[1] : themeObj.error;
      cBRed = a ? a[9] : themeObj.error;
      cBlue = a ? a[4] : (themeObj.prop || themeObj.fn);
      cCur = themeObj.cursor;
    }
    var sp = function (col, txt, extra) {
      return '<span style="color:' + col + ';' + (extra || '') + '">' + escHtml(txt) + '</span>';
    };
    var prompt = sp(cMag, '~/project', 'font-weight:600;') + ' ' + sp(cCyan, '(main)') + ' ' + sp(cDim, '$');
    return [
      prompt + ' git status -sb',
      sp(cBMag, '## main...origin/main'),
      sp(cYellow, ' M') + ' src/module.py',
      sp(cGreen, ' A') + ' tests/test_core.py',
      sp(cRed, ' D') + ' src/deprecated.py',
      '',
      prompt + ' ls -la',
      sp(cBlue, 'drwxr-xr-x', 'font-weight:600;') + '  src/         ' + sp(cGreen, 'run.sh*'),
      sp(cBlue, 'drwxr-xr-x', 'font-weight:600;') + '  tests/       ' + sp(cBMag, 'bundle.tar.gz'),
      sp(cCyan, 'lrwxr-xr-x') + '  current -&gt; v1 ' + sp(cDim, 'README.md'),
      '',
      prompt + ' run-tests',
      sp(cGreen, '34 passed') + ', ' + sp(cYellow, '1 skipped') + ' ' + sp(cDim, 'in 0.42s'),
      sp(cRed, 'E') + '  ' + sp(cBRed, 'ValueError:') + ' count must be positive',
      '',
      prompt + ' <span style="display:inline-block; width:8px; height:14px; background:' + cCur + '; vertical-align:middle;"></span>'
    ].join('\n');
  }

  global.AlbedoSnippets = {
    LANGUAGES: LANGUAGES,
    renderCode: renderCode,
    renderShell: renderShell
  };
})(window);
