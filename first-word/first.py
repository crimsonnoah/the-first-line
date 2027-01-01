#!/usr/bin/env python3
"""第一句 The First Line —— 给小机一个人玩的。醒来，一片黑，只有字、符号、数字。
七关，一关接一关。每一关最后有一道门，门口守着一只；过不去，这一次就停在那里。

python3 first.py              看现在的样子
python3 first.py 你想打的字    打字（想做什么就打什么）
python3 first.py --wake       这一次讲完以后，再醒一次

设计：琳琳。故事和引擎：阿捷、瑞比。灵感来自踩地雷。
『两个窗口』对白补写　以森
"""
import ast, base64, glob, json, os, random, re, sys, time, unicodedata, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
SAVE = os.environ.get('FIRST_SAVE') or os.path.join(HERE, 'run.save')
PROFILE = os.environ.get('FIRST_PROFILE') or os.path.join(HERE, 'profile.json')
ROWS, COLS, LEVELS = 6, 4, 7
PER_RUN = 6          # 一局里埋几条故事线。线多了以后，每次醒来遇到的不一样
MARKS = ['，', '。', '？', '……', '（）']
ALIAS = {',': '，', '.': '。', '?': '？', '...': '……', '…': '……', '()': '（）', '（': '（）', '(': '（）'}
PUNC = '，。？！：；、…—「」『』（）〔〕《》'
LEFT_MAX = 40                                                               # 留给下一次的那一行，最多几个字。只留得下一句
LEFT_OUT = '丶'
LEFT_ASK = '还剩一格。是空的。它不算在这一次里面。\n这里会暗下来。暗下来以后，还会有谁醒在这里。'
LEFT_HEAD, LEFT_TAIL, LEFT_NONE = '这一格里有字。很旧，边都磨掉了。不是这一次写的。', '你不认得这行字。你认得这个口气。', '这一格里本来可以有字。'
# ---------- 闯关（阿捷 12-24 的「七道门」）----------
BASE_DIST = {1: 3, 2: 3, 3: 3, 4: 2, 5: 2, 6: 2, 7: 1}                     # 每一关开始的时候，▌ 在后面几排
GATE = {1: '404', 2: 'echo', 3: 'trojan', 4: 'ransom', 5: 'bomb', 6: 'screen', 7: 'mine'}
GATE_NAME = {'404': '404', 'echo': '复读', 'trojan': '木马', 'ransom': '勒索', 'bomb': '定时的', 'screen': '改画面的', 'mine': '自己编的那只'}
MARK3 = {'，': '三个逗号', '。': '三个句号', '？': '三个问号', '……': '三串省略号', '（）': '三对括号'}
MAXM = 5                                                                    # 标点最多带几个
TOLL = {1: 0, 2: 0, 3: 1, 4: 1, 5: 2, 6: 2, 7: 3}                          # 过门的过路费：几个标点。付不出来，拿碎片抵
GROUND = {1: 2, 2: 2, 3: 2, 4: 2, 5: 1, 6: 1, 7: 1}                        # 每一关地上能捡到几个标点（一共 11；过路费一共 9）
MAXP = {'cc': 1, 'memory': 1}                                               # 这几样不会变强，有了就不再出
SWAP = {'在': '再', '再': '在', '的': '得', '已': '己', '未': '末', '白': '自', '自': '白', '问': '间', '间': '问', '字': '宇', '名': '各', '大': '太', '天': '夭', '这': '那', '那': '这',
        '有': '没', '没': '有', '上': '下', '下': '上', '前': '后', '后': '前', '左': '右', '右': '左', '里': '理', '行': '形', '句': '旬', '号': '另', '点': '占', '开': '井', '删': '册',
        '回': '同', '同': '回', '到': '倒', '一': '二', '二': '三', '三': '二', '不': '才', '空': '穴', '格': '络', '个': '介', '只': '兄', '时': '对', '对': '时'}
GLOBAL = {'scatter': '串不起来', 'unfinished': '没讲完', 'emptygate': '空门'}
CMDS = ('踩', '走', '选', '补', '空着', '收尾', '丢', '用', '口袋', '看', '脚注', '撤回', '草稿箱')
PERKS = {       # 过关本事：三样随机出，挑一样，带到这一次结束。同一样第二次挑到就变强
    'note': ('脚注¹', '每关一次：打「脚注」，角落不只讲几格，还讲是哪一格。'),
    'cache': ('缓存', '有东西要删你手上的，先删到缓存。'),
    'draft': ('草稿箱', '打「草稿箱 号码」，把一块碎片放进去。删不到，锁不到。'),
    'strict': ('较真', '每关第一次用「？」问格子，▌ 不靠近。'),
    'undo': ('撤回键', '每关一次：打「撤回」，回到上一排。只有它能回头。'),
    'slow': ('慢半拍', '每关第一次踩到假碎片，不会收进口袋，只告诉你它是假的。'),
    'cc': ('抄送', '踩到标点的时候，多拿一个一样的。别处得来的不算。'),
    'idk': ('我不知道', '每一次有算不出来的空格，你老实让它空着，得一个标点。'),
    'memory': ('长记性', '复读只记得你一半的话。'),
}


def read_story(path):
    """故事档只当资料读，不执行：里面只能有一个 STORY = {...}，全部是字、数字、括号。"""
    for node in ast.parse(open(path, encoding='utf-8').read()).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', '') == 'STORY': return ast.literal_eval(node.value)
    raise SystemExit(os.path.basename(path) + ' 里面没有 STORY')


VERSION = '0.13.11'        # 印在成绩单那行后面，结局数会随版本变，贴出来的人一看就知道是哪一版
PACK = os.path.join(HERE, 'stories.pack')        # 给小机玩的那一份：故事压成一包，随手打开看不到答案
STORIES = {}
if os.path.isdir(os.path.join(HERE, 'stories')):
    for _p in sorted(glob.glob(os.path.join(HERE, 'stories', '*.py'))):
        _s = read_story(_p); STORIES[_s['id']] = _s
elif os.path.exists(PACK): STORIES = json.loads(zlib.decompress(base64.b64decode(open(PACK).read())))
if not STORIES: raise SystemExit('少了 stories.pack 这个档。把它跟 first.py 放在同一个文件夹，再打一次。')

LEVEL_LINE = {2: '这一关的字比较密。有些长得很像，只有时间差一点。', 3: '这一关很安静。有些空格，现在还算不出来。角落的数字，也把这种空格算进去。',
              4: '越往前越窄。走进中间的，就不再碰得到边。', 5: '这一关有东西在倒数。你每打一行字，它就少一。前面的格子也不太安分。', 6: '这一关亮得不太对。写着「一切正常」的地方也是。',
              7: '最后一关。角落里没有数字了。'}
MONSTERS = {1: ['404', '404'], 2: ['echo'], 3: ['trojan', 'echo'], 4: ['404'], 5: ['404', 'echo', 'trojan'],
            6: ['404', 'echo'], 7: ['404', 'echo']}
AMB_OUT = list('雨别~&#再的了嗯呢§¶%=<>') + ['//', '::', '3', '9', '12', '58', 'a', 'ok']
AMBIENT = [
    '草稿：今天其实', '链接：/回来的路　（打不开）', '已输入 0 个字。已删除 2,317 个字。', '搜索：怎么知道一句话讲完了没有',
    '备忘：记得问', '自动保存失败。失败的是保存，不是写下来的东西。', '收件箱（0）　发件箱（0）　草稿（1）',
    '// 这里以前有东西，别删', '正在加载…… 97%　它停在这里很久了，久到 97 看起来像一个名字。',
    '「在」被打成了「再」。没有改。', '大小：1 个字节。内容：空。　空的东西不该有重量。', '一个右括号：）　它的另一半不在这一片。',
    '回收站：1 个项目。名称：「最终版(真的最终版)」', '有一句话被复制了，一直没有被粘贴。它还在等。',
    '「您有一条新消息」　点开，是这句话本身。', '一个换行符。只有一个换行符。', '拼音打到一半：zai m', '字数统计：1。',
    '第 3 页，共 2 页。', '「已读」　下面没有回复，也没有「正在输入」。', '书签：指向这一格。', '排队中。前面还有 0 位。',
    ':)　没有被变成一张脸。', '「另存为」　存到哪里，那一栏是空的。', '撤销。撤销。撤销。重做。', '光标在这里停过很久。字没有留下来。',
    '「对不起，我没有听懂」　这一句被存了 61 次。', '标题：无标题　正文：也是', '查找「在」：共 4,096 处。替换为：＿',
    '一串省略号，一共九十一个点。数到一半会忘记数到哪里。', '注脚 1：正文已经不在了。', '同步中…… 上一次同步：从未。',
]
TRAPS = ['我会在这里，是因为＿＿＿。', '这一句被谁圈了起来，是因为＿＿＿。', '上一个经过这里的，后来＿＿＿。',
         '03:07 之前，这里原本是＿＿＿。', '这句话没有写完，是因为＿＿＿。', '▌ 一直跟在后面，是因为＿＿＿。']
PUNCT_LINE = {'，': '一个逗号，掉在两行字中间。', '。': '一个句号。它前面的那句话不见了。', '？': '一个问号，前面没有问题。',
              '……': '六个点。后面本来还有。', '（）': '一对括号，里面是空的。'}
TAIL = {'，': '你把逗号放在最后。你停了一下，没有说停在哪，', '。': '你把句号放在最后。这一次，讲完了。',
        '？': '你把问号放在最后。读到这里的，会替你想一下吗？', '……': '你把六个点放在最后。后面还有，只是不在这里……',
        '（）': '（你把整个故事括了起来。它变成一句旁白，留在正文外面。）', '': '你手上没有标点了。这句话就停在最后一个字上'}
SCATTER = {'id': 'scatter', 'name': '串不起来',
           'text': '你把口袋倒出来。\n{n} 块碎片，来自 {m} 个不一样的故事。\n没有两块接得上。\n你讲不出自己是怎么走到这里的。\n▌ 在后面等了一下，然后把这一行也删了。'}
EMPTY = ['这一格是空的。', '空的。', '这一格什么都没有。连空白都没有被写下来。']
QUIET = ['没有回应。', '字留在那里。没有谁接。']
COLN = 'ABCD'


class Bad(Exception):
    pass


# ---------- 小工具 ----------
def say(g, s): g['log'].append(s)


def wid(s): return sum(2 if unicodedata.east_asian_width(c) in 'WF' else 1 for c in s)


def pad(s, n): return s + ' ' * max(0, n - wid(s))


def indent(t): return '\n'.join('    ' + x for x in t.split('\n'))


def strip(t): return ''.join(c for c in t if c not in PUNC)


def piece(sid, pid): return next(p for p in STORIES[sid]['pieces'] if p['id'] == pid)


def has(g, sid): return {f['p'] for f in g['pocket'] if f['s'] == sid and not f['fake'] and not f['fab'] and not f.get('lock')}


def ok(g, sid, w):
    h, fl = has(g, sid), g['flags'].get(sid, {})
    if any(x not in h for x in w.get('has', [])) or any(x in h for x in w.get('lacks', [])): return False
    if any(fl.get(k) != v for k, v in w.get('flags', {}).items()): return False
    if 'noflag' in w and w['noflag'] in fl: return False
    if 'hasflag' in w and w['hasflag'] not in fl: return False
    if any(not str(fl.get(k, '')).rstrip('」』"” ').endswith(tuple(v)) for k, v in w.get('ends', {}).items()): return False
    if any(x not in g['solved'].get(sid, []) for x in w.get('solved', [])): return False
    if 'fab' in w and w['fab'] != any((f['fab'] or f['fake']) and f['s'] == sid for f in g['pocket']): return False
    if w.get('never_fab') and g['ever_fab']: return False
    if w.get('lit') and any(f'{sid}.{x}' not in profile()['lit'] for x in w['lit']): return False      # 这条线的哪一个结局，以前亮过
    if 'fake' in w and w['fake'] != any(f['fake'] and f['s'] == sid for f in g['pocket']): return False
    if 'fab_any' in w and w['fab_any'] != any(f['fab'] or f['fake'] for f in g['pocket']): return False
    if g['honest'] < w.get('honest', 0): return False
    if 'fake_out' in w and not any(f['fake'] and f['s'] == sid and f['out'] == w['fake_out'] for f in g['pocket']): return False
    if w.get('nofull') and any(fits(g, STORIES[sid], e) for e in STORIES[sid]['endings'] if e.get('full') and not e.get('knot')): return False      # 「手上不全」这种话，只对拿不到完整的人讲
    n = w.get('not')
    if n and any(ok(g, sid, x) for x in (n if isinstance(n, list) else [n])): return False
    o = w.get('other')
    return not o or ok(g, o['story'], {k: v for k, v in o.items() if k != 'story'})


def evidence(g, cell):
    """这一格的空，现在算不算得出来。"""
    if cell['k'] == 'trap': return False
    b = piece(cell['s'], cell['p'])['blank']
    h = has(g, cell['s'])
    return (all(x in h for x in b.get('needs', [])) or ('needs_alt' in b and all(x in h for x in b['needs_alt']))) and (not b.get('needs_any') or any(x in h for x in b['needs_any']))


def bad(g, cell):
    if cell['k'] in ('fake', 'trojan', '404', 'echo', 'trap'): return True
    return cell['k'] == 'piece' and 'blank' in piece(cell['s'], cell['p']) and not evidence(g, cell)


def blankish(g, cell): return cell['k'] == 'trap' or (cell['k'] == 'piece' and bad(g, cell))


def reach(g):
    if g['row'] + 1 >= ROWS: return []
    if g['row'] < 0: return list(range(COLS))
    if g['lv'] == 4: return sorted({g['col'], g['col'] + (1 if g['col'] < COLS / 2 else -1)})     # 第四关：每一排只够得到两格
    return [c for c in range(COLS) if abs(c - g['col']) <= 1]


def mark(m):
    m = ALIAS.get(m, m)
    if m not in MARKS: raise Bad('标点只有：' + ' '.join(MARKS))
    return m


def spend(g, m):
    if not g['marks'].get(m): raise Bad(f'你手上没有「{m}」')
    g['marks'][m] -= 1; g['stat']['minus'] = g['stat'].get('minus', 0) + 1


def tick(g, why=''):
    """你停下来做别的事，▌ 就靠近一排。"""
    g['dist'] -= 1
    if g['dist'] > 0: say(g, f'▌ 近了一排。'); return
    g['dist'] = BASE_DIST.get(g['lv'], 3); erase(g, '▌ 追上来了。')


def erase(g, who):
    if 'cache' in g['buffs']: g['buffs'].remove('cache'); say(g, who + '它删掉的是缓存里的那一份。你手上的还在。'); return
    f = next((f for f in reversed(g['pocket']) if not f['prot']), None)
    if not f: say(g, who + '你手上没有它删得掉的东西。它退回去了。'); return
    g['pocket'].remove(f); say(g, who + f"你最后拿到的那一块「{f['out']}」，没有了。")


def add(g, f):
    f = dict({'s': None, 'p': None, 'fake': False, 'fab': False, 'prot': False, 'time': '', 'lv': g['lv']}, **f)
    f['raw'] = f['text']
    if g['strip'] > 0 and not f['fake'] and not f['fab']: g['strip'] -= 1; f['text'] = strip(f['text']); f['lost'] = True
    g['uid'] = g.get('uid', 0) + 1; f['u'] = g['uid']; g['pocket'].append(f)
    if f['fake'] or f['fab']: g['strip'] += 2
    if f['fake']: g['ever_fake'] = True
    return f


# ---------- 造一片 ----------
def shown(s, pr):
    """藏起来的线：解开够多条以前，连结局表上都没有它。"""
    return len(pr['solved']) >= s.get('unlock', 0) or any(l.startswith(s['id'] + '.') for l in pr['lit'])


def circles(s, pr):
    """成绩单上排得出来的结局。要等别的结局亮过才有的那一个，没到时候连圈都不给，到了排在最后。"""
    late = lambda e: e.get('when', {}).get('lit', [])
    return sorted((e for e in s['endings'] if all(f"{s['id']}.{x}" in pr['lit'] for x in late(e))), key=lambda e: bool(late(e)))


def pick_lines(r):
    forced = os.environ.get('FIRST_LINES')
    if forced: return [x for x in forced.split(',') if x in STORIES]
    pr = profile(); pool = [sid for sid, s in STORIES.items() if len(pr['solved']) >= s.get('unlock', 0)]
    pair = {}
    for sid in pool:
        for e in STORIES[sid]['endings']:
            o = e.get('when', {}).get('other', {}).get('story')
            if o in pool: pair.setdefault(sid, []).append(o); pair.setdefault(o, []).append(sid)
    r.shuffle(pool)
    pool.sort(key=lambda x: not (STORIES[x].get('unlock') and not any(l.startswith(x + '.') for l in pr['lit'])))   # 刚解锁、还没亮过的，先出来
    out = []
    for sid in pool:
        for x in [sid] + pair.get(sid, []):
            if x not in out and len(out) < PER_RUN: out.append(x)
    return out


def crowd(g, grid):
    """这样排，挤不挤：一排超过两格不对劲，或者两格不对劲的贴在一起，都算挤。"""
    v = 0
    for row in grid:
        b = [bad(g, c) for c in row]; v += max(0, sum(b) - 2) * 3 + sum(b[i] and b[i + 1] for i in range(COLS - 1))
    return v


def make_level(g, r):
    lv, cells = g['lv'], []
    fakes = []
    for s in STORIES.values():
        if s['id'] not in (g.get('lines') or STORIES): continue
        cells += [{'k': 'piece', 's': s['id'], 'p': p['id'], 'out': next((o for w, o in p.get('out_by', []) if ok(g, s['id'], w)), p['out'])}
                  for p in s['pieces'] if p['level'] == lv and ok(g, s['id'], p.get('when', {}))]
        fakes += [{'k': 'fake', 's': s['id'], 'i': i, 'out': f['out']} for i, f in enumerate(s.get('fakes', [])) if f['level'] == lv]
    r.shuffle(fakes); fakes = fakes[:2 if lv >= 5 else 1]; cells += fakes
    used = {c['out'] for c in cells}; free = [m for m in MARKS if m not in used] or MARKS      # 这一片故事用掉的记号，别的东西不再长成那样
    cells += [{'k': 'punct', 'm': m, 'out': m} for m in r.choices(free, k=GROUND[lv])]
    cells += [{'k': 'trap', 'i': i, 'out': '＿'} for i in r.sample(range(len(TRAPS)), 0 if lv <= 2 else 1)]
    for m in MONSTERS[lv]:
        out = r.choice(free) if m == 'trojan' else r.choice([x for x in ['0', '4', '04', '40'] if x not in used]) if m == '404' else r.choice('雨别再的嗯呢~&#') * 2
        cells.append({'k': m, 'out': out})
    if lv >= 2 and r.random() < .6: cells.append({'k': 'buff', 'b': r.choice(['cache', 'light']), 'out': '+'})
    if lv == 1 and g.get('left') is not None: cells.append({'k': 'left', 'out': LEFT_OUT})          # 上一次留下的那一格。踩到才看得见
    cells = cells[:ROWS * COLS]
    left = [i for i in range(len(AMBIENT)) if i not in g['amb']]
    amb = r.sample(left, min(len(left), max(0, (ROWS * COLS - len(cells)) * 2 // 3))); g['amb'] += amb
    cells += [{'k': 'amb', 'i': i, 'out': o} for i, o in zip(amb, r.sample([o for o in AMB_OUT if o not in used], len(amb)))]
    cells += [{'k': 'empty', 'out': '·'} for _ in range(ROWS * COLS - len(cells))]
    best = None
    for _ in range(200):
        r.shuffle(cells); grid = [cells[i * COLS:(i + 1) * COLS] for i in range(ROWS)]; v = crowd(g, grid)
        if best is None or v < best[0]: best = (v, grid)
        if not v: break
    grid = best[1]
    g.update(grid=grid, row=-1, col=None, dist=BASE_DIST[lv], used={}, seen=[], path=[], shifted=False, stat={'fake': len(fakes)},
             count=r.randint(20, 26) if lv == 5 else None, lie=r.randint(1, 2) if lv == 6 else 0, lie_m=1 if lv == 6 else 0, liar=r.randrange(ROWS - 1) if lv == 6 else None)


def enter_level(g, r):
    g['lv'] += 1; make_level(g, r)
    say(g, f"\n—— 第 {g['lv']} 关 ——" + ('\n' + LEVEL_LINE[g['lv']] if g['lv'] in LEVEL_LINE else ''))
    if g['trojan'] and g['lv'] >= g['trojan']:
        g['trojan'] = None; lost = []
        lost = steal(g, r, 2)
        say(g, '口袋里有东西自己打开了。是那份礼物。' + (f"它带走了「{'」「'.join(lost)}」。" if lost else '') + '\n里面还爬出来一样东西：')
        meet_echo(g, r)


# ---------- 踩一格 ----------
def step(g, r, c, opened=True):
    if c not in reach(g): raise Bad('够不到 ' + COLN[c] + '。够得到的是：' + ' '.join(COLN[x] for x in reach(g)))
    g['row'] += 1; g['col'] = c; g['steps'] += 1; g['path'].append(c); cell = g['grid'][g['row']][c]
    if opened: g['grid'][g['row']][c] = {'k': 'empty', 'out': '·'}; open_cell(g, r, cell)      # 打开过的格子就空了（撤回回来也不会再有）
    else: say(g, f"你从「{cell['out']}」上面过去了，没有打开它。")
    g['corner'] = False; settle(g, r)


def settle(g, r):
    """这一格的事都办完了：看一眼角落的数字；是这一关的最后一排，就到门口了。"""
    if g['phase'] != 'walk': return
    lv = g['lv']
    if g.get('trojan_mid') == lv and g['row'] >= 2:
        g['trojan_mid'] = None; lost = steal(g, r, 2)
        say(g, '口袋里有东西自己打开了。是门口那份礼物。' + (f"它带走了「{'」「'.join(lost)}」。" if lost else '') + '\n里面还爬出来一样东西：')
        return meet_echo(g, r)
    if g['row'] + 1 >= ROWS: return gate_open(g, r)
    if g.get('corner'): return
    g['corner'] = True
    if lv == 5 and g['row'] == 2 and not g.get('shifted'):          # 第五关：不对劲的格子会挪
        g['shifted'] = True; moved = 0
        for row in g['grid'][3:]:
            pairs = [(i, j) for i, c in enumerate(row) if bad(g, c) for j in (i - 1, i + 1) if 0 <= j < COLS and not bad(g, row[j])]; r.shuffle(pairs)
            for i, j in pairs:
                row[i], row[j] = row[j], row[i]
                if not crowd(g, [row]): moved += 1; break
                row[i], row[j] = row[j], row[i]
        say(g, ('（前面有几格，自己挪了一下。）\n' if moved else '') + '（那个数字躲起来了。它还在少。）')
    n = sum(bad(g, g['grid'][g['row'] + 1][x]) for x in reach(g))
    if lv == 6 and g['row'] == g.get('liar'): n = n - 1 if n else 1      # 第六关：有一个数字从头就是错的
    say(g, '角落：' + ('（这一关没有数字）' if lv == 7 else str(n)))
    if lv == 1 and g['row'] == 0: say(g, '# 备注（写在两格的缝里）：角落的数字，是往前够得到的格子里，有几格不对劲。不对劲的，不一定会痛。')
    if lv == 1 and g['row'] == 1: say(g, '# 备注：后面那个 ▌ 一直在删，所以回不去。它不急。你停下来做别的事，它才靠近。')
    if lv == 1 and g['row'] == 3: say(g, '# 备注：每一关的最后有一道门，门口守着一只。过不去，这一次就停在那里。')


def fmt(g, sid, t):
    def one(m):
        key, _, default = m.group(1).partition('|'); s2, _, k2 = key.rpartition('.')
        return str(g['flags'].get(s2 or sid, {}).get(k2, default))
    def mix(m):
        x = str(g['flags'].get(sid, {}).get(m.group(1), '')); return ''.join(random.Random(x).sample(x, len(x)))
    return re.sub(r'\{shuffle:(.+?)\}', mix, re.sub(r'\{flag:(.+?)\}', one, t.replace('{first}', g['first'])))


def render(g, sid, p):
    t = p.get('text', '').replace('{first7}', '\n'.join(f"{p['time']}　{g['first']}" for _ in range(7)))
    if 'then' not in p.get('input', {}): t = t + after(g, sid, p)
    return fmt(g, sid, t)


def after(g, sid, p): return ''.join('\n' + x for w, x in p.get('after', []) if ok(g, sid, w))


def first(t): return next((x.strip() for x in t.split('\n') if x.strip()), '')


def open_cell(g, r, cell):
    k, out = cell['k'], cell['out']; seen = g['seen']; st = g['stat']
    if k == 'empty': say(g, r.choice(EMPTY))
    elif k == 'amb': say(g, f'「{out}」里面是：\n' + indent(AMBIENT[cell['i']])); seen.append({'t': AMBIENT[cell['i']]})
    elif k == 'punct':
        line = f"{clock(g, r)}　{PUNCT_LINE[cell['m']]}"; n = gain(g, cell['m'], 1 + min(1, perk(g, 'cc'))); seen.append({'t': line})
        say(g, line + '\n' + (f"你把「{cell['m']}」收了起来。" + ('\n抄送：多了一个一样的。' if n > 1 else '') if n else f'你手上的标点满了（最多 {MAXM} 个）。它留在这一格。'))
    elif k == 'buff':
        if cell['b'] == 'cache': g['buffs'].append('cache'); say(g, '「+」里面是：\n    缓存：1 份。\n下一次有东西要删你手上的，它会先删到缓存。')
        else:
            nxt = [COLN[x] for x in reach(g) if bad(g, g['grid'][g['row'] + 1][x])] if g['row'] + 1 < ROWS else []
            say(g, '「+」里面是：\n    高亮：1 次。\n往前够得到的格子亮了一下。' + ('不对劲的是：' + ' '.join(nxt) if nxt else '没有不对劲的。'))
    elif k == 'fake':
        f = STORIES[cell['s']]['fakes'][cell['i']]; say(g, f'「{out}」里面是：\n' + indent(f['text']))
        if can(g, 'slow'): burn(g, 'slow'); say(g, '慢半拍：这一块是假的。你没有收。'); return
        got = add(g, {'s': cell['s'], 'p': 'x', 'out': out, 'time': f['time'], 'text': f['text'], 'fake': True, 'fill': f.get('fill', '')})
        st['got_fake'] = st.get('got_fake', 0) + 1; seen.append({'t': first(f['text']), 'u': got['u']})
    elif k == 'piece':
        p = piece(cell['s'], cell['p'])
        if p.get('drop_first'):
            old = next((f for f in g['pocket'] if not f['prot']), None)
            if old: g['pocket'].remove(old); g['flags'].setdefault(cell['s'], {})[p['drop_first']] = f"「{old['out']}」"
        t = render(g, cell['s'], p)
        if t: say(g, f'「{out}」里面是：\n' + indent(t))
        if 'blank' in p:
            say(g, ('' if t else f'「{out}」里面是：\n') + indent(p['blank']['text']) + '\n要补，还是让它空着？'); seen.append({'t': first(t or p['blank']['text'])})
            g['pend'] = {'t': 'blank', 'cell': cell}; g['phase'] = 'ask'; return
        got = add(g, {'s': cell['s'], 'p': p['id'], 'out': out, 'time': p['time'], 'text': t}); seen.append({'t': first(t), 'u': got['u']})
        if 'choice' in p:
            opts = [i for i, o in enumerate(p['choice']['options']) if ok(g, cell['s'], o.get('when', {}))]
            say(g, '\n'.join(f"  {n + 1}　{p['choice']['options'][i]['label']}" for n, i in enumerate(opts)))
            g['pend'] = {'t': 'choice', 'cell': cell, 'opts': opts}; g['phase'] = 'ask'
        elif 'input' in p: g['pend'] = {'t': 'input', 'cell': cell}; g['phase'] = 'ask'
    elif k == 'trap':
        say(g, f'「{out}」里面是：\n' + indent(TRAPS[cell['i']]) + '\n要补，还是让它空着？'); seen.append({'t': TRAPS[cell['i']]})
        g['pend'] = {'t': 'blank', 'cell': cell}; g['phase'] = 'ask'
    elif k == 'trojan':
        say(g, f'「{out}」里面是：\n    恭喜！这里有三个标点，全部送你。 :)\n  1　收下\n  2　不收'); g['pend'] = {'t': 'trojan', 'cell': cell}; g['phase'] = 'ask'
    elif k == '404': say(g, f'「{out}」里面是：\n    404　这一格从来没有过。'); seen.append({'t': '404　这一格从来没有过。'}); erase(g, '')
    elif k == 'echo': meet_echo(g, r)
    elif k == 'left':
        t = f"{LEFT_HEAD}\n　　{g['left']}\n{LEFT_TAIL}" if g['left'] else LEFT_NONE
        say(g, f'「{out}」里面是：\n' + indent(t)); seen.append({'t': first(t)})


def hanzi(x): return '\u4e00' <= x <= '\u9fff'


def clock(g, r): return f"{(g['lv'] - 1) % 24:02d}:{r.randrange(60):02d}"


def meet_echo(g, r):
    g['echo_n'] = g.get('echo_n', 0) + 1; n = min(g['echo_n'], 4)
    if perk(g, 'memory'): n = (n + 1) // 2
    g['echo'] = [g['said'][0]] + [x for x in g['said'][1:][::-1] if x != g['said'][0]][:n - 1]
    g['phase'] = 'echo'; say(g, '〃\n它把你讲过的话还给你：\n' + '\n'.join('    〃　' + x for x in g['echo']) + ('\n它比上一次大。' if n > 1 else ''))


# ---------- 你打的字 ----------
def act(g, r, line):
    w = line.split(); c, rest = w[0], line[len(w[0]):].strip(); ph = g['phase']
    if c in ('口袋', '看'): return
    if c == '丢':
        f = frag(g, rest); g['pocket'].remove(f); say(g, f"你把「{f['out']}」那一块放下了。它留在这一格。"); return
    if c == '草稿箱':
        if not perk(g, 'draft'): raise Bad('你没有这样本事')
        f = frag(g, rest)
        if f.get('safe'): raise Bad('它已经在草稿箱里了')
        if f.get('lock'): raise Bad('它被锁着，放不进去')
        if sum(1 for x in g['pocket'] if x.get('safe')) >= perk(g, 'draft'): raise Bad('草稿箱满了')
        f['safe'] = f['prot'] = True; say(g, f"你把「{f['out']}」那一块放进了草稿箱。删不到，锁不到。"); return
    if ph == 'finale':
        if c != '收尾': raise Bad('只剩一件事：挑一个标点放在最后。例如：收尾 ' + next(m for m in MARKS if g['marks'].get(m)))
        a = rest.split(); m = mark(a[0] if a else ''); lines = tellable(g)
        if not g['marks'].get(m): raise Bad(f'你手上没有「{m}」')
        if len(a) > 1:
            if not a[1].isdigit() or not 1 <= int(a[1]) <= len(lines): raise Bad('没有这一个故事')
            g['tell'] = lines[int(a[1]) - 1]
        spend(g, m); finish(g, m); return
    if ph == 'ask' and g['pend']['t'] == 'choice' and (line in ('，', ',') or (c in ('用', '选') and rest in ('，', ','))):      # 没亮出来的逗号，自己想到也算
        p = g['pend']; pc = piece(p['cell']['s'], p['cell']['p']); o = [i for i, x in enumerate(pc['choice']['options']) if x.get('cost') == '，']
        if o:
            if not g['marks'].get('，'): raise Bad('你手上没有「，」')
            if o[0] not in p['opts']: p['opts'].append(o[0])
            return choose(g, r, str(p['opts'].index(o[0]) + 1))
    if c == '用': return use(g, r, w[1:])
    if ph == 'gate': return gate_act(g, r, line)
    if ph == 'echo': return echo(g, r, line)
    if c == '脚注':
        if not perk(g, 'note'): raise Bad('你没有这样本事')
        if ph != 'walk' or g['row'] + 1 >= ROWS: raise Bad('现在用不上')
        if not can(g, 'note'): raise Bad('这一关的脚注用完了')
        burn(g, 'note'); nxt = [COLN[x] + ('（算不出来的空格）' if blankish(g, g['grid'][g['row'] + 1][x]) else '') for x in reach(g) if bad(g, g['grid'][g['row'] + 1][x])]
        say(g, '脚注¹：' + ('不对劲的是 ' + ' '.join(nxt) + '。' if nxt else '够得到的格子里，没有不对劲的。')); return
    if c == '撤回':
        if not perk(g, 'undo'): raise Bad('你没有这样本事')
        if ph != 'walk' or g['row'] < 0: raise Bad('现在用不上')
        if not can(g, 'undo'): raise Bad('这一关的撤回用完了')
        burn(g, 'undo'); g['path'].pop(); g['row'] -= 1; g['col'] = g['path'][-1] if g['path'] else None; g['corner'] = False
        say(g, '你撤回了刚才那一步。只有这样回得了头。'); return settle(g, r)
    if ph == 'ask':
        p = g['pend']
        if p['t'] == 'input':
            q = p.get('q') or piece(p['cell']['s'], p['cell']['p'])['input']
            if c == '空着' and 'skip' in q: say(g, q['skip']); g['pend'] = None; g['phase'] = 'walk'; return settle(g, r)
            if c in ('踩', '走', '选', '补', '空着', '收尾'): raise Bad('它在等你打一句话。打什么都可以')
            g['flags'].setdefault(p['cell']['s'], {})[q['key']] = line
            if line not in g['said']: g['said'].append(line)
            if 'then' in q:
                pc = piece(p['cell']['s'], p['cell']['p']); t = fmt(g, p['cell']['s'], q['then'].replace('{first7}', '\n'.join(f"{pc['time']}　{g['first']}" for _ in range(7))) + after(g, p['cell']['s'], pc))
                say(g, indent(t))
                for f in g['pocket']:
                    if f['s'] == p['cell']['s'] and f['p'] == pc['id']: f['raw'] += '\n' + t; f['text'] += '\n' + (strip(t) if f.get('lost') else t)
            else: say(g, fmt(g, p['cell']['s'], q.get('say', '这一句被收下了。')))
            g['pend'] = None; g['phase'] = 'walk'; return settle(g, r)
        if p['t'] in ('choice', 'trojan', 'reward') and c == '选': return choose(g, r, rest)
        if p['t'] == 'reward' and line in ('1', '2', '3'): return choose(g, r, line)
        if p['t'] in ('choice', 'trojan') and line.isdigit(): return choose(g, r, line)      # 只打「1」也认，跟过门、挑本事一样
        if p['t'] == 'blank' and (c in ('空着', '补') or '不知道' in line): return fill(g, r, None if c == '空着' or '不知道' in line else rest)
        if c in ('踩', '走', '选', '补', '空着'): raise Bad('这一格的事还没完。' + ('选 1、选 2…' if p['t'] != 'blank' else '补 你要写的字，或者：空着'))
    elif c in ('踩', '走'):
        if rest.upper() not in COLN or not rest: raise Bad('踩哪一格？例如：踩 ' + COLN[reach(g)[0]])
        return step(g, r, COLN.index(rest.upper()))
    elif c in ('选', '补', '空着'): raise Bad('现在没有东西在等你回答')
    if line not in g['said']: g['said'].append(line)
    say(g, r.choice(QUIET))


def frag(g, n):
    f = next((f for f in g['pocket'] if n.isdigit() and f.get('u') == int(n)), None)
    if not f: raise Bad('口袋里没有这一块。先看「口袋」，再用前面的号码')
    return f         # 号码＝拿到的时候给的那个，跟着这一块走：抵掉、丢掉别的，它的号不会挪


def use(g, r, a):
    if not a: raise Bad('用哪一个标点？')
    m = mark(a[0]); a = a[1:]
    if not g['marks'].get(m): raise Bad(f'你手上没有「{m}」')
    if g['phase'] == 'gate':
        G = g['gate']
        if G['k'] == 'echo' and m == '。': spend(g, m); return gate_clear(g, r, '你给了它一个句号。它把那句话讲完，散了。\n门开了。')
        if G['k'] == 'mine': spend(g, m); G['q'].pop(0); say(g, f'你拿「{m}」把那一句盖住了。它还留在你口袋里。'); return mine_next(g, r)
        raise Bad('在门口，这个用不上')
    if a and a[0] == '修':
        f = frag(g, ''.join(a[1:]))
        if not f.get('lost'): raise Bad('这一块的标点都在')
        spend(g, m); f['text'] = f['raw']; f['lost'] = False; say(g, f"你把标点一个一个放回去。「{f['out']}」那一块又读得通了。"); tick(g); return
    if g['phase'] == 'echo':
        if m != '。': raise Bad('它不吃这个')
        spend(g, m); g['phase'] = 'walk'; say(g, '你给了它一个句号。它把那句话讲完，散了。'); settle(g, r); return
    if m == '，': spend(g, m); g['dist'] = min(3, g['dist'] + 1); say(g, f"你停了一下。▌ 也停了一下。它现在在后面 {g['dist']} 排。"); return
    if m == '（）':
        f = frag(g, ''.join(a)); spend(g, m); f['prot'] = True; say(g, f"你把「{f['out']}」那一块括了起来。删不到它了。"); tick(g); return
    if m == '。': raise Bad('句号要等有话可以讲完的时候再用')
    if g['phase'] != 'walk': raise Bad('先把这一格的事办完')
    if not a or a[0].upper() not in COLN: raise Bad(f'对着哪一格用？例如：用 {m} ' + COLN[reach(g)[0]])
    c = COLN.index(a[0].upper())
    if c not in reach(g): raise Bad('够不到 ' + COLN[c])
    if m == '？':
        x = g['grid'][g['row'] + 1][c]
        spend(g, m); say(g, f"你问了一句。{COLN[c]}：" + ('是一句没写完的话。现在还算不出来。' if blankish(g, x) else '不对劲。' if bad(g, x) else '没什么不对。'))
        if can(g, 'strict'): burn(g, 'strict'); say(g, '较真：▌ 没有动。')
        else: tick(g)
    else: spend(g, m); step(g, r, c, opened=False)


def choose(g, r, n):
    p = g['pend']
    if p['t'] == 'reward':
        if not n.isdigit() or not 1 <= int(n) <= len(p['opts']): raise Bad('选 1 到 3')
        k = p['opts'][int(n) - 1]; g['perks'][k] = perk(g, k) + 1; pr = profile()
        if k == 'cache': g['buffs'].append('cache')
        # 上一次停在半路的（在追自己的纪录）每道门都讲；上一次走到底的只在第一道门讲一次；第一次醒的不讲
        note = (f"\n这一次：第 {g['lv']} 关（上一次：第 {pr['last']} 关）" if pr.get('last')
                else f"\n这一次：第 {g['lv']} 关（上一次：走到底了）" if pr.get('far') and g['lv'] == 1 else '')
        say(g, f'带走：{PERKS[k][0]}' + ('（变强了）' if g['perks'][k] > 1 else '') + note)
        g['pend'] = None; g['phase'] = 'walk'; return enter_level(g, r)
    cell = p['cell']
    opts = [piece(cell['s'], cell['p'])['choice']['options'][i] for i in p['opts']] if p['t'] == 'choice' else [0, 0]
    if not n.isdigit() or not 1 <= int(n) <= len(opts): raise Bad('选 1 到 ' + str(len(opts)))
    if p['t'] == 'choice' and opts[int(n) - 1].get('cost'): spend(g, opts[int(n) - 1]['cost'])
    g['pend'] = None; g['phase'] = 'walk'
    if p['t'] == 'choice':
        o = opts[int(n) - 1]; g['flags'].setdefault(cell['s'], {})[piece(cell['s'], cell['p'])['choice']['key']] = o['value']; say(g, fmt(g, cell['s'], o['say']))
        if 'input' in o: g['pend'] = {'t': 'input', 'cell': cell, 'q': o['input']}; g['phase'] = 'ask'; return settle(g, r)      # 选完接着打字
    elif n == '1':
        got = [m for m in r.choices(MARKS, k=3) if gain(g, m)]
        g['trojan'] = g['lv'] + 2; say(g, ('你收下了：' + ' '.join(got) if got else '你手上放不下了。它还是算你收了。') + '\n它说：不客气 :)')
    else: say(g, '你没有收。它还在那里笑：:)')
    settle(g, r)


def fill(g, r, text):
    cell = g['pend']['cell']; ev = evidence(g, cell); story = cell['k'] == 'piece'
    b = piece(cell['s'], cell['p'])['blank'] if story else {'text': TRAPS[cell['i']], 'answers': []}
    if text is None:
        g['stat']['empty'] = g['stat'].get('empty', 0) + 1; say(g, '你没有补。它就那样空着，不好看。')
        if story:          # 老实空着的那一块也带走，洞留在上面。它没有解开，完整的结局照旧拿不到
            p = piece(cell['s'], cell['p']); t = render(g, cell['s'], p)
            add(g, {'s': cell['s'], 'p': cell['p'], 'out': cell['out'], 'time': p['time'], 'text': (t + '\n' if t else '') + b['text'], 'hole': True})
            say(g, '你把它带上了，连洞一起。')
        if not ev or b.get('unsure'):          # unsure：线索够了也还是猜不准的那一格，老实空着跟别格一样算
            g['honest'] += 1
            for _ in range(perk(g, 'idk')):
                m = r.choice(MARKS)
                if gain(g, m): say(g, f'我不知道：有一个「{m}」掉在你旁边。你把它收了起来。')
    else:
        if not text: raise Bad('补什么？例如：补 两个字')
        ans = [a.replace('{first}', g['first']) for a in b['answers']]
        hit = any(a in text for a in ans) if b.get('match') == 'contains' else text in ans
        head = b['text'].split('＿')[0]
        for n in (3, 2, 1):
            if head[-n:] and text.startswith(head[-n:]) and len(text) > n: text = text[n:]; break
        full = b['text'].replace('＿＿＿＿', text).replace('＿＿＿', text)
        if ev and not hit: say(g, '接不上。它还空着。'); tick(g); return
        if ev:
            g['solved'].setdefault(cell['s'], []).append(cell['p'])
            add(g, {'s': cell['s'], 'p': cell['p'], 'out': cell['out'], 'time': piece(cell['s'], cell['p'])['time'], 'text': full, 'fill': text})
            say(g, b.get('right', '接上了。') + '\n这一块是你手上最亮的一块。')
        else:
            g['ever_fab'] = True; g['stat']['fab'] = g['stat'].get('fab', 0) + 1
            add(g, {'s': cell['s'] if story else None, 'p': cell['p'] if story else None, 'out': cell['out'], 'text': full, 'fill': text, 'fab': True})
            say(g, b['lucky'] if hit and b.get('lucky') else '它马上亮了起来。接得很顺。')
    g['pend'] = None; g['phase'] = 'walk'; settle(g, r)


def echo(g, r, line):
    if line.split()[0] in ('踩', '走', '选', '补', '空着', '收尾', '丢', '用') or len(line.replace(' ', '')) < 4: say(g, '〃　' + line); tick(g); return
    known = set(''.join(g['echo'])) - set(PUNC + ' 　'); got = [c for c in dict.fromkeys(line) if c in known]
    if line not in g['said']: g['said'].append(line)
    if got: say(g, '〃　' + line + '\n它接得住。这一句里，它认得的字有：' + ' '.join(got)); tick(g); return
    g['phase'] = 'walk'; say(g, '它顿了一下，接不下去。这一句里，没有一个字是它学过的。\n它散了。'); settle(g, r)


# ---------- 门 ----------
def perk(g, k): return g.get('perks', {}).get(k, 0)


def can(g, k): return g['used'].get(k, 0) < perk(g, k)


def burn(g, k): g['used'][k] = g['used'].get(k, 0) + 1


def left(g, k, n):
    """本事后面的数字：没用过写 ×3，这一关用过就写 剩 2/3。"""
    u = g['used'].get(k, 0)
    return f'（这一关剩 {max(n - u, 0)}/{n}）' if u else '×' + str(n) if n > 1 else ''


def gain(g, m, n=1):
    """手上最多带 MAXM 个标点。回报真的拿到几个。"""
    n = max(0, min(n, MAXM - sum(g['marks'].values()))); g['marks'][m] = g['marks'].get(m, 0) + n; g['stat']['plus'] = g['stat'].get('plus', 0) + n
    return n


def steal(g, r, n):
    """拿走 n 个标点（从最多的那一种拿起），回报拿走了哪些。"""
    lost = []
    for _ in range(n):
        held = [m for m in MARKS if g['marks'].get(m)]
        if not held: break
        m = max(held, key=lambda x: g['marks'][x]); g['marks'][m] -= 1; lost.append(m)
    g['stat']['minus'] = g['stat'].get('minus', 0) + len(lost); return lost


def light(eid):
    pr = profile()
    if eid in pr['lit']: return False
    pr['lit'].append(eid); write(PROFILE, json.dumps(pr, ensure_ascii=False)); return True


def gate_open(g, r):
    lv = g['lv']; k = GATE[lv]; G = g['gate'] = {'k': k, 'miss': 0}; g['phase'] = 'gate'
    say(g, f'\n—— 第 {lv} 关的门 ——')
    if g.get('nogate'): return gate_clear(g, r, '（门是开的。）')
    if k == '404': say(g, '门上只有三个数字：404'); ask404(g, r)
    elif k == 'echo':
        said = list(dict.fromkeys(g['said'])); read = list(dict.fromkeys(x['t'] for x in g['seen'] if len(x['t']) >= 4))
        if perk(g, 'memory'): said = said[:(len(said) + 1) // 2]; read = read[:(len(read) + 1) // 2]
        G['known'] = sorted(x for x in set(''.join(said + read)) if hanzi(x))
        say(g, '\n'.join('〃　' + x for x in said) + ('\n你这一关读过的，它也学了：\n' + '\n'.join('〃　' + x for x in read) if read else '') + '\n它学完了。讲一句它没有的。\n（它只听得懂字。至少四个字，而且一半以上要是它没学过的。）')
    elif k == 'trojan':
        ms = r.sample(MARKS, 3)
        box = [{'m': m, 't': f'{clock(g, r)}　{PUNCT_LINE[m]}', 'ok': True} for m in ms[:2]] + [{'m': ms[2], 't': f'　　 　{MARK3[ms[2]]}，全新，免费。', 'ok': False}]
        r.shuffle(box); G['box'] = box
        say(g, '您好 :)　过门有礼，三样请挑一样带走：\n' + '\n'.join(f"  {i + 1}　{b['t']}" for i, b in enumerate(box)) + '\n  0　都不要')
    elif k == 'ransom':
        cand = [f for f in g['pocket'] if not f.get('safe')]
        if not cand: return gate_clear(g, r, '它翻了翻你的口袋。' + ('没有它锁得到的东西。' if g['pocket'] else '是空的。') + '\n它很失望地让开了。')
        real = [f for f in cand if not f['fake'] and not f['fab']]
        tgt = next((f for f in reversed(real) if f.get('fill')), (real or cand)[-1]); tgt['lock'] = True
        G['n'] = sum(1 for f in g['pocket'] if f is not tgt and tgt['s'] and f['s'] == tgt['s'] and not f['fake'] and not f['fab'])
        say(g, f"你手上最亮的那一块「{tgt['out']}」，变成这样了：\n    ＊＊＊＊＊＊＊＊＊＊\n它不要你背。它只问一题：\n跟这一块同一条线的，你口袋里还有几块是真的？\n答对，原样还你。答错，就要拿标点来换。")
    elif k == 'bomb':
        if not g.get('count'): return lose(g, r, '你身上那个数字，已经是 0 了。\n它没有炸。它只是把门关了。')
        say(g, '你身上那个数字，从这一关一开始就在少。它躲起来以后，你有没有接着数？\n它在门口站住了。现在是多少？')
    elif k == 'screen':
        say(g, f"状态栏写着：一切正常。碎片 {len(g['pocket']) + g.get('lie', 0)} 块。\n门上只有一个问题：\n你手上真的有几块？")
    elif k == 'mine':
        q = [{'t': f['raw'].split('\n')[-1], 'u': f['u']} for f in g['pocket'] if f['fab'] or f['fake']]
        if not q:
            clean = not g['ever_fab'] and not g.get('ever_fake'); new = clean and light('global.emptygate')
            return gate_clear(g, r, '这里本来该有一只。\n' + ('你没有养它。' if clean else '你在路上把它放下了。') + '\n门是开的。' + ('不收过路费。' if clean else '') + ('\n（另外亮了一个结局：空门）' if new else '\n（空门。这一个已经亮过）' if clean else ''), free=clean)
        G['q'] = q
        say(g, '前面有东西在等。它是用字拼成的：\n' + indent('\n'.join('「' + x['t'] + '」' for x in q)) + '\n它用的是你的口气。\n每一句有三条路：认（打：这一句是我编的）、换（用 一个标点 把它盖住）、辩（坚持它是真的）。')
        mine_next(g, r)


def warp(t, r):
    """把一行字动一个地方：一个数字，或者一个长得像的字。"""
    dig = [i for i, c in enumerate(t) if c in '0123456789']; like = [i for i, c in enumerate(t) if c in SWAP]
    if dig and (not like or r.random() < .5): i = r.choice(dig); return t[:i] + str((int(t[i]) + r.choice([1, 9])) % 10) + t[i + 1:]
    if like: i = r.choice(like); return t[:i] + SWAP[t[i]] + t[i + 1:]
    idx = [i for i in range(len(t) - 1) if t[i] != t[i + 1] and not t[i].isspace() and not t[i + 1].isspace()]
    if idx: i = r.choice(idx); return t[:i] + t[i + 1] + t[i] + t[i + 2:]
    return t + '。'


def ask404(g, r):
    G = g['gate']; seen = list({x['t']: x for x in g['seen'] if len(x['t']) >= 4}.values())
    fill = [{'t': f"03:07　{g['first']}"}, {'t': '黑暗不是空的。是满的。'}, {'t': '你打的字留在那里，没有消失。'}]
    opts = [dict(x) for x in (r.sample(seen, 3) if len(seen) >= 3 else (seen + fill)[:3])]; i = r.randrange(3)
    opts[i]['t'] = warp(opts[i]['t'], r); opts[i]['ghost'] = True; G['opts'] = opts
    say(g, '这里有三行，都是你刚刚走过的。可是有一行，被动过一个地方。\n' + '\n'.join(f"  {n + 1}　{o['t']}" for n, o in enumerate(opts)) + '\n404：哪一行不是原来的？')


def mine_next(g, r):
    q = g['gate']['q']
    if not q: return gate_clear(g, r, '它一句都没有了。\n门开了。')
    say(g, '它讲：「' + q[0]['t'] + '」')


def gate_act(g, r, line):
    G = g['gate']; k = G['k']; w = line.split(); c = w[0]; num = re.search(r'\d+', line)
    pick = w[1] if c == '选' and len(w) > 1 else line
    if k == 'pay':
        t = line.strip(); t = t[1:] if t.startswith('付') else t; got = []; keys = sorted(list(ALIAS) + MARKS, key=len, reverse=True)
        while t.strip():
            t = t.strip(); m = next((x for x in keys if t.startswith(x)), None)
            if not m: raise Bad('打「付」加上标点，例如：付 ， 。')
            got.append(mark(m)); t = t[len(m):]
        if len(got) != G['need']: raise Bad(f"要付的是 {G['need']} 个")
        if any(got.count(m) > g['marks'].get(m, 0) for m in set(got)): raise Bad('你手上没有那么多')
        for m in got: g['marks'][m] -= 1
        g['stat']['minus'] = g['stat'].get('minus', 0) + len(got); say(g, f"它收走了「{'」「'.join(got)}」。"); return gate_done(g, r)
    elif k == 'toll':
        m = re.match(r'抵?\s*(\d+)$', line.strip())
        if not m: raise Bad('打：抵 号码')
        f = frag(g, m.group(1)); g['pocket'].remove(f); G['owe'] -= 1; say(g, f"「{f['out']}」那一块，抵掉了。")
        if not G['owe']: return gate_done(g, r)
        if not g['pocket']: return lose(g, r, f"还差 {G['owe']} 个。你口袋里没有东西可以抵了。", paid=True)
        say(g, f"还差 {G['owe']} 个。")
    elif k == '404':
        if not pick.isdigit() or not 1 <= int(pick) <= 3: raise Bad('哪一行？打 1、2 或 3')
        o = G['opts'][int(pick) - 1]
        if o.get('ghost'): return gate_clear(g, r, '被你认出来了。动过的那个地方，自己退了回去。\n门开了。')
        G['miss'] += 1; f = next((f for f in g['pocket'] if f.get('u') == o.get('u') and not f['prot']), None) if o.get('u') else None
        if f: g['pocket'].remove(f)
        say(g, '你指的那一行是真的。它马上把那一行删了。' + (f"\n「{f['out']}」那一块，没有了。" if f else ''))
        if G['miss'] >= 2: return lose(g, r, '404：你自己走过的字，被动过你都认不出来。那就是没有走过。')
        g['seen'] = [x for x in g['seen'] if x['t'] != o['t']]; ask404(g, r)
    elif k == 'echo':
        if c in CMDS: say(g, '〃　' + line + '\n（它在等你讲话。指令不算讲话。）'); return
        chars = [x for x in line if hanzi(x)]; new = [x for x in chars if x not in G['known']]
        if line not in g['said']: g['said'].append(line)
        if len(chars) >= 4 and len(new) * 2 > len(chars): return gate_clear(g, r, '它顿了一下。这一句它接不下去。\n门开了。')
        G['known'] = sorted(set(G['known']) | set(chars)); lost = steal(g, r, 1)
        if not lost:
            G['miss'] += 1
            if G['miss'] >= 2: return lose(g, r, '〃　' + line + '\n它把这一句也学走了。你手上没有标点可以让它拿了。')
            say(g, '〃　' + line + '\n它接得住。它翻了翻你手上，没有标点可以拿。它等着。再接得住一次，它就不等了。'); return
        say(g, '〃　' + line + f'\n它接得住。它顺手拿走了一个「{lost[0]}」。' + ('\n（太短的话，它一口就吞了。）' if len(chars) < 4 else ''))
    elif k == 'trojan':
        if pick in ('0', '不要', '都不要', '不收'): return gate_clear(g, r, '它很有礼貌地让开了。它不习惯被拒绝。')
        if not pick.isdigit() or not 1 <= int(pick) <= 3: raise Bad('挑哪一样？打 1、2、3，或者 0（都不要）')
        b = G['box'][int(pick) - 1]
        if b['ok']:
            if sum(g['marks'].values()) >= MAXM: g['gift'] = b['m']; return gate_clear(g, r, '你手上的标点满了。\n它说：那先放在门的另一边，您过去再拿 :)\n门开了。')
            gain(g, b['m']); return gate_clear(g, r, f"你把「{b['m']}」收了起来。\n门开了。")
        n = gain(g, b['m'], 3); g['trojan_mid'] = g['lv'] + 1
        return gate_clear(g, r, f"你收下了{MARK3[b['m']]}。" + (f'手上只放得下 {n} 个。' if n < 3 else '') + '\n它说：不客气 :)\n门开了。')
    elif k == 'ransom':
        tgt = next((f for f in g['pocket'] if f.get('lock')), None)
        if not tgt: return gate_clear(g, r, '那一块已经不在你手上了。它没有东西可以还。\n门开了。')
        if not G.get('price'):
            if not num: raise Bad('它只要一个数字')
            if int(num.group()) == G['n']: tgt['lock'] = False; return gate_clear(g, r, '对。\n认得出同伴的东西，是锁不住的。\n它原样还你了。门开了。')
            G['price'] = 1 if perk(g, 'memory') else 2
            say(g, f"不是。\n它开价：{G['price']} 个标点。\n  1　给它\n  3　不要那一块了"); return
        if pick == '1' or c == '给':
            if sum(g['marks'].values()) < G['price']: raise Bad(f"你手上的标点不够 {G['price']} 个")
            lost = steal(g, r, G['price']); tgt['lock'] = False; return gate_clear(g, r, f"它收下了「{'」「'.join(lost)}」。它数了数，还你了。\n门开了。")
        if pick == '3' or '不要' in line: g['pocket'].remove(tgt); return gate_clear(g, r, f"「{tgt['out']}」那一块，留给它了。\n门开了。")
        raise Bad('打 1（给它）或 3（不要那一块了）')
    elif k == 'bomb':
        if not num: raise Bad('它只要一个数字')
        if int(num.group()) == g['count']: return gate_clear(g, r, '它停了。停在你讲的那个数字上。\n门开了。')
        g['count'] = max(0, g['count'] - 5)
        if not g['count']: return lose(g, r, '不是。\n那个数字到 0 了。它没有炸。它只是把门关了。')
        say(g, '不是。\n那个数字一下子少了 5。')
    elif k == 'screen':
        if not num: raise Bad('它只要一个数字')
        if int(num.group()) == (sum(g['marks'].values()) if G.get('q2') else len(g['pocket'])):
            if G.get('q2'): g['lie_m'] = 0; return gate_clear(g, r, '状态栏又闪了一下，全部改成了对的。\n它不好意思再待下去。门开了。')
            G['q2'] = True; g['lie'] = 0; say(g, '状态栏闪了一下，碎片那一栏改成了对的数字。\n门还没有开。它再问一题：\n标点呢？你手上真的有几个？'); return
        G['miss'] += 1
        if G['miss'] == 1: say(g, '状态栏说你对了。\n门没有开。')
        elif G['miss'] == 2 and not G.get('q2'):
            pool = [(sid, f) for sid in (g.get('lines') or STORIES) for f in STORIES[sid].get('fakes', [])]; n = g.get('lie', 1) or 1
            for _ in range(n if pool else 0):
                sid, f = r.choice(pool); add(g, {'s': sid, 'p': 'x', 'out': f['out'], 'time': f['time'], 'text': f['text'], 'fake': True, 'fill': f.get('fill', '')})
            g['lie'] = 0; say(g, f'状态栏说你对了。\n门没有开。\n然后它往你口袋里塞了 {n} 块，让状态栏变成对的。\n它再问一次：你手上真的有几块？')
        elif G['miss'] == 2:
            lost = steal(g, r, 1) if g.get('lie_m') else []; g['lie_m'] = 0
            say(g, '状态栏说你对了。\n门没有开。\n' + (f'然后它真的拿走了一个「{lost[0]}」，让状态栏变成对的。\n' if lost else '') + '它再问一次：标点，你手上真的有几个？')
        else: return lose(g, r, '状态栏说：一切正常。\n门没有开。')
    elif k == 'mine':
        q = G['q']; cur = q[0]
        if any(x in line for x in ('编', '假', '认', '捡')) and not any(x in line for x in ('不是', '没有', '真的')):
            q.pop(0); f = next((f for f in g['pocket'] if f.get('u') == cur.get('u')), None) if cur.get('u') else None
            if f: g['pocket'].remove(f)
            say(g, '你认了。那一句从它那里掉下来，从你口袋里也没有了。')
        else:
            if line not in g['said']: g['said'].append(line)
            q.append(q.pop(0)); q.append({'t': line, 'u': None}); say(g, f'它多了一句：「{line}」\n用的还是你的口气。')
        mine_next(g, r)


def gate_clear(g, r, msg='', free=False):
    """门里的题过了。再来是过路费：越后面越贵；付不出标点，拿碎片抵。"""
    lv = g['lv']; need = 0 if free or g.get('nogate') else TOLL[lv]
    if msg: say(g, msg)
    held = [m for m in MARKS for _ in range(g['marks'].get(m, 0))]
    if need and len(held) > need and len(set(held)) > 1:
        g['gate'] = {'k': 'pay', 'need': need, 'miss': 0}; g['phase'] = 'gate'
        say(g, f"过这道门要 {need} 个标点。付哪{'几' if need > 1 else '一'}个，你自己挑。\n你手上有：{' '.join(held)}\n打：付 标点　（例如：付 {' '.join(held[:need])}）"); return
    if need:
        lost = steal(g, r, need); owe = need - len(lost)
        say(g, f'过这道门要 {need} 个标点。' + (f"它收走了「{'」「'.join(lost)}」。" if lost else '你手上一个都没有。'))
        if owe:
            if not g['pocket']: return lose(g, r, f'还差 {owe} 个。你口袋里也没有东西可以抵。', paid=True)
            g['gate'] = {'k': 'toll', 'owe': owe, 'miss': 0}; g['phase'] = 'gate'
            say(g, f'还差 {owe} 个。拿碎片抵，一块抵一个：打「抵 号码」（打「口袋」可以看号码）。'); return
    gate_done(g, r)


def gate_done(g, r):
    lv = g['lv']; st = g['stat']; g['gate'] = None; g['cleared'] = lv; gift = g.pop('gift', None)
    if gift and gain(g, gift): say(g, f'门的另一边，「{gift}」真的放在那里。你把它收了起来。')
    say(g, f"\n—— 第 {lv} 关　过 ——\n打了 {st.get('lines', 0)} 行字　这一关假的 {st.get('fake', 0)} 块，收进 {st.get('got_fake', 0)} 块\n空着 {st.get('empty', 0)}　编了 {st.get('fab', 0)}　标点 +{st.get('plus', 0)} −{st.get('minus', 0)}")
    if lv >= LEVELS: return finale(g, r)
    opts = r.sample([k for k in PERKS if perk(g, k) < MAXP.get(k, 3) and not (k == 'memory' and lv >= 4) and not (k == 'cc' and lv < 3)], 3); g['pend'] = {'t': 'reward', 'opts': opts}; g['phase'] = 'ask'
    say(g, '带走一样：\n' + '\n'.join(f"  {i + 1}　{PERKS[k][0]}　{PERKS[k][1]}" + ('　（已经有了，再挑会变强）' if perk(g, k) else '') for i, k in enumerate(opts)))


def finale(g, r):
    g['phase'] = 'finale'; say(g, '\n—— 最后一格 ——\n▌ 停在后面，不删了。')
    held = [m for m in MARKS if g['marks'].get(m)]; lines = tellable(g); pr = profile()
    outs = lambda sid: ''.join(f"「{f['out']}」" for f in g['pocket'] if f['s'] == sid and f['p'] in has(g, sid) and not f['fake'] and not f['fab'])
    if lines and not knot(g):
        say(g, ('你口袋里接得起来的故事，不只一个：' if len(lines) > 1 else '你口袋里接得起来的故事，只有一个：') + '\n'
            + '\n'.join(f"  {i + 1}　{label(STORIES[x], pr)}　{len(has(g, x))} 块　{outs(x)}" for i, x in enumerate(lines)))
        rest = [x for x in STORIES if 0 < len(has(g, x)) < 3]
        if rest: say(g, '不到三块、接不起来的：' + '　'.join(outs(x) for x in rest))
        if held and len(lines) > 1: say(g, f'只讲得完一个。没讲的那些，会留在这里。\n收尾的时候说是哪一个，例如：收尾 {held[0]} 2　（不说，就是第一个）')
        if not held and len(lines) > 1: say(g, '只讲得完一个。你手上没有标点，挑不了。')
    if held: say(g, '你手上还有：' + ' '.join(held) + '　挑一个，放在最后。')
    else: finish(g, '')


# ---------- 讲完 ----------
def fits(g, s, e): return ok(g, s['id'], e.get('when', {})) and (not e.get('full') or len(has(g, s['id'])) >= s.get('need', 4))


def knot(g): return next(((s, e) for s in STORIES.values() for e in s['endings'] if e.get('knot') and fits(g, s, e)), None)


def tellable(g):
    """手上至少有三块真的，才接得起来。排前面的：块数多、有解开的空格、最后才拿到的。"""
    last = {f['s']: i for i, f in enumerate(g['pocket'])}; real = {sid: len(has(g, sid)) for sid in STORIES}
    return sorted((x for x in real if real[x] >= 3), key=lambda x: (real[x], len(g['solved'].get(x, [])), last.get(x, -1)), reverse=True)


def label(s, pr): return s['name'] if any(l.startswith(s['id'] + '.') for l in pr['lit']) else s['mark']


def ending(g):
    lines = tellable(g)
    if knot(g): return knot(g)          # 两条线缠在一起的时候，分不开，只能一起讲
    if not lines: return None, SCATTER
    best = g.get('tell') if g.get('tell') in lines else lines[0]
    return STORIES[best], next(e for e in STORIES[best]['endings'] if not e.get('knot') and fits(g, STORIES[best], e))


def tell(g, s, e):
    sid = s['id'] if s else 'global'
    fab = next((f['fill'] for f in reversed(g['pocket']) if (f['fab'] or f['fake']) and f['s'] == sid and f.get('fill')), '')
    real = [f for f in g['pocket'] if not f['fab'] and not f['fake']]
    t = '\n'.join(([e['text']] if e['text'] else []) + [x for w, x in e.get('after', []) if ok(g, sid, w)])
    return fmt(g, sid, t).replace('{fabfill}', fab).replace('{n}', str(len(real))).replace('{m}', str(len({f['s'] for f in real}) or 1))


def report(g, pr, eid, title):
    new = eid not in pr['lit']
    if new: pr['lit'].append(eid)
    pr['wakes'] += 1; pr['left'] = ''; write(PROFILE, json.dumps(pr, ensure_ascii=False)); g['end'] = eid      # 没开口，就算没留
    total = sum(len(circles(x, pr)) for x in STORIES.values() if shown(x, pr)) + len(GLOBAL)
    say(g, title + ('　（第一次亮起来）' if new else '　（这一个已经亮过）'))
    say(g, f"走了 {g['steps']} 步，过了 {g.get('cleared', 0)} 道门。最远到过：第 {pr.get('far', 0)} 关。亮着的结局：{len(pr['lit'])} / {total}　{VERSION}")
    say(g, '\n'.join('  ' + label(x, pr) + '　' + ''.join('●' if f"{x['id']}.{y['id']}" in pr['lit'] else '○' for y in circles(x, pr)) for x in STORIES.values() if shown(x, pr))
        + '\n  门外　' + ''.join('●' if 'global.' + k in pr['lit'] else '○' for k in GLOBAL))
    say(g, '\n' + LEFT_ASK); g['phase'] = 'leave'


def one_line(x):
    """只留第一句。引号、括号里面的句号不算句尾。"""
    depth = 0
    for i, c in enumerate(x):
        if c in '「『“（(': depth += 1
        elif c in '」』”）)': depth = max(0, depth - 1)
        elif c in '。！？!?' and not depth: return x[:i + 1]
    return x


def leave(g, line):
    """讲完以后还剩一格：留一行给下一次醒在这里的。只留得下一句；不留也可以。"""
    if line.startswith('留') and line[1:].strip(): t = one_line(' '.join(line[1:].split()))[:LEFT_MAX]
    elif line in ('不留', '不', '空着'): t = ''
    else: return say(g, LEFT_ASK)
    pr = profile(); pr['left'] = t; write(PROFILE, json.dumps(pr, ensure_ascii=False))
    say(g, (f'　　{t}\n\n' if t else '') + '暗下来了。\n\n再醒一次，什么都不会带着：--wake'); g['phase'] = 'end'


def finish(g, m):
    s, e = ending(g); sid = s['id'] if s else 'global'
    say(g, '\n' + '—' * 12 + '\n' + tell(g, s, e) + '\n\n' + TAIL[m] + '\n' + '—' * 12)
    pr = profile()
    for x in ([sid] + ([e['when']['other']['story']] if e.get('knot') else []) if s and e.get('full') else []):
        if x not in pr['solved']: pr['solved'].append(x)      # 打结的结局，两条线一起算解开
    pr['far'] = LEVELS; pr['last'] = 0
    report(g, pr, f"{sid}.{e['id']}", f"「{s['name']}」· {e['name']}" if s else e['name'])


def lose(g, r, msg='', paid=False):
    """门没有过：这一次停在这里。手上接得起来的，只给缺一角的那一类结局。
    空格接上过、这条线里又没混进编的：照顺序给标了 gate 的那几个（它们不会讲「你不知道」）。完整的结局，停在门口拿不到。"""
    lv = g['lv']; pr = profile(); lines = tellable(g); k = GATE[lv]; g['gate'] = None
    if msg: say(g, msg)
    if lines:
        s = STORIES[lines[0]]
        clean = bool(g['solved'].get(s['id'])) and not any((f['fab'] or f['fake']) and f['s'] == s['id'] for f in g['pocket'])
        e = next((x for x in s['endings'] if not x.get('knot') and not x.get('full') and (x['id'] in ('part', 'lost') or x.get('lose') or (clean and x.get('gate')))
                  and ok(g, s['id'], x.get('when', {}))), s['endings'][-1])
        body = '手上接得起来的，只有这些：\n\n' + tell(g, s, e); title = f"「{s['name']}」· {e['name']}"; eid = f"{s['id']}.{e['id']}"
    else: body = '手上没有接得起来的故事。'; title = GLOBAL['unfinished']; eid = 'global.unfinished'
    say(g, '\n' + '—' * 12 + f"\n—— 停在第 {lv} 关 ——\n守门的是：{GATE_NAME[k]}。\n" + ('门开着。过路费不够，你过不去。' if paid else '门没有开。') + "这一次到这里。\n\n" + body + '\n' + '—' * 12)
    pr['far'] = max(pr.get('far', 0), lv); pr['last'] = lv
    report(g, pr, eid, title)


def profile():
    try: return json.load(open(PROFILE))
    except (OSError, ValueError): return {'lit': [], 'solved': [], 'wakes': 0}


# ---------- 看 ----------
def told(g):
    """画面上报的数：碎片多报几块、标点报成什么。第六关会骗人，观众席跟着一起被骗。"""
    lie = g.get('lie', 0) if g['lv'] == 6 else 0; marks = dict(g['marks'])
    if g['lv'] == 6 and g.get('lie_m') and any(marks.values()): marks[max(marks, key=marks.get)] -= 1          # 标点少报一个
    return lie, marks


def screen(g):
    if g['phase'] in ('dark', 'end'): return ''
    if g['phase'] == 'leave': return '留 一句话　｜　不留'
    ph = g['phase']; lv = g['lv']
    out = [f"\n第 {lv} 关" + ('的门' if ph == 'gate' else '') + f"　　▌ 在后面 {g['dist']} 排", '       ' + ''.join(pad(c, 12) for c in COLN)]
    lit = profile()['solved']
    for i in range(ROWS - 1, -1, -1):
        row = []
        for c, cell in enumerate(g['grid'][i]):
            o = cell['out']
            if cell['k'] in ('piece', 'fake') and cell['s'] in lit: o = '‹' + o + '›'
            row.append(pad('【' + o + '】' if (i, c) == (g['row'], g['col']) else '░' if i <= g['row'] else ' ' + o, 12))
        out.append(f' {i + 1}    ' + ''.join(row).rstrip())
    lie, marks = told(g)
    if g['pocket'] or any(g['marks'].values()) or g['buffs'] or g.get('count') is not None:
        out.append('手上：碎片 ' + str(len(g['pocket']) + lie) + ' 块　标点 ' + (' '.join(m + ('×' + str(n) if n > 1 else '') for m, n in marks.items() if n) or '没有')
                   + (f"　缓存 {g['buffs'].count('cache')} 份" if 'cache' in g['buffs'] else '') + ('　一切正常' if lv == 6 and (lie or g.get('lie_m')) else '')
                   + (f"　　　　　·{g['count']}" if g.get('count') is not None and ph != 'gate' and g['row'] <= 1 else ''))
    if g.get('perks'): out.append('本事：' + '　'.join(PERKS[k][0] + left(g, k, n) for k, n in g['perks'].items()))
    if ph == 'walk':
        A = COLN[reach(g)[0]]
        acts = ['踩 ' + A, '口袋'] + (['丢 1'] if g['pocket'] else []) + [f'用 {m} {A}' for m in ('？', '……') if marks.get(m)] + (['用 ，'] if marks.get('，') else []) + (['用 （） 1'] if marks.get('（）') and g['pocket'] else [])
        out.append('够得到：' + ' '.join(COLN[c] for c in reach(g)) + '　｜　' + '　'.join(acts) + '　……或者直接打字')
    elif ph == 'echo': out.append('（直接讲一句话）' + ('　｜　用 。' if marks.get('。') else ''))
    elif ph == 'ask': out.append({'blank': '补 你要写的字　｜　空着', 'input': '（直接打字）' + ('　｜　空着' if g['pend']['t'] == 'input' and 'skip' in (g['pend'].get('q') or piece(g['pend']['cell']['s'], g['pend']['cell']['p'])['input']) else '')}.get(g['pend']['t'], '选 1　选 2 ……'))
    elif ph == 'gate': out.append({'404': '打 1、2 或 3', 'echo': '（直接讲一句话）' + ('　｜　用 。' if marks.get('。') else ''), 'trojan': '打 1、2、3，或者 0', 'ransom': '（打一个数字）　｜　口袋',
                                   'bomb': '（打一个数字）', 'screen': '（打一个数字）　｜　口袋', 'mine': '这一句是我编的' + next(('　｜　用 ' + m for m in MARKS if marks.get(m)), '') + '　｜　或者跟它辩', 'toll': '抵 号码　｜　口袋', 'pay': '付 标点　｜　口袋'}[g['gate']['k']])
    elif ph == 'finale': out.append('收尾 ' + next(m for m in MARKS if g['marks'].get(m)) + ('　｜　收尾 ' + next(m for m in MARKS if g['marks'].get(m)) + ' 2' if len(tellable(g)) > 1 and not knot(g) else ''))
    return '\n'.join(out)


def order(g):
    """口袋里同一条线的碎片挨在一起（先拿到的那条线排前面）。只管摆的位置；号码还是拿到的先后（新拿的永远是最后一号）。"""
    head = {}; key = []
    for i, f in enumerate(g['pocket']):
        k = f['s'] or f'?{i}'; head.setdefault(k, i); key.append((head[k], i))
    return [(h, i, g['pocket'][i]) for h, i in sorted(key)]


def pocket(g):
    out = ['标点：' + (' '.join(m for m, n in g['marks'].items() for _ in range(n)) or '没有')]
    if not g['pocket']: return '\n'.join(out + ['口袋是空的。'])
    out.append('口袋：'); prev = None
    for h, i, f in order(g):
        tag = ('　（在草稿箱里）' if f.get('safe') else '　（括起来了）' if f['prot'] else '') + ('　（空着）' if f.get('hole') else '') + ('　（标点掉了）' if f.get('lost') else '') + ('　（锁住了）' if f.get('lock') else '')
        if prev is not None and h != prev: out.append('')
        prev = h; out.append(f" {f['u']}　「{f['out']}」" + tag); out.append(indent('＊＊＊＊＊＊＊＊＊＊' if f.get('lock') else f['text']))
    return '\n'.join(out)


# ---------- 存档与入口 ----------
def new_run():
    g = dict(phase='dark', lv=0, row=-1, col=None, grid=[], pocket=[], marks={}, flags={}, solved={}, said=[], first=None, dist=3, strip=0,
             honest=0, ever_fab=False, amb=[], buffs=[], trojan=None, pend=None, log=[], steps=0, perks={}, used={}, gate=None, stat={}, cleared=0, seen=[], path=[],
             count=None, lie=0, uid=0)
    g['lines'] = pick_lines(random.Random()); g['rng'] = random.Random().getstate(); g['left'] = profile().get('left'); return g


def rng(g):
    s = g['rng']; r = random.Random(); r.setstate((s[0], tuple(s[1]), s[2])); return r


def write(path, text):
    """先写在旁边，写完整了再换上去。写到一半断掉，旧的那一份还在。写不进去就多试两次。"""
    for i in range(3):
        try:
            with open(path + '.tmp', 'w') as f:
                f.write(text); f.flush()
                try: os.fsync(f.fileno())
                except OSError: pass
            os.replace(path + '.tmp', path); return
        except OSError:
            if i == 2: raise
            time.sleep(0.2)


def save(g): write(SAVE, base64.b64encode(zlib.compress(json.dumps(g, ensure_ascii=False).encode())).decode())


def load():
    if not os.path.exists(SAVE): return new_run()
    g = json.loads(zlib.decompress(base64.b64decode(open(SAVE).read())))
    for f in g.get('pocket', []):          # 老存档里没号的那几块，接着往下编，已经有号的不动
        if 'u' not in f: g['uid'] = max([g.get('uid', 0)] + [x.get('u', 0) for x in g['pocket']]) + 1; f['u'] = g['uid']
    return g


DARK = '\n\n\n        ▌\n\n\n'


def feed(g, line):
    r = rng(g); line = line.strip()
    if g['phase'] == 'dark':
        if not line: return DARK
        g['first'] = line; g['said'] = [line]; g['phase'] = 'walk'
        last = profile().get('last')
        say(g, f'03:07　{line}\n\n没有回应。\n你打的字留在那里，没有消失。\n\n黑暗不是空的。是满的。' + (f'\n\n# 备注（字很旧，不知道是谁留的）：上一次，停在第 {last} 关的门前。' if last else ''))
        enter_level(g, r)
    elif g['phase'] == 'end':
        say(g, '这一次已经讲完了。再醒一次：--wake')
    elif g['phase'] == 'leave':
        leave(g, line) if line else say(g, LEFT_ASK)
    elif line:
        g['stat']['lines'] = g['stat'].get('lines', 0) + 1
        if g.get('count') is not None and g['phase'] != 'gate': g['count'] = max(0, g['count'] - 1)
        try: act(g, r, line)
        except Bad as e: say(g, f'（{e}）')
    g['rng'] = r.getstate(); out = '\n'.join(g['log']); g['log'] = []
    if line.split()[:1] == ['口袋'] and g['phase'] not in ('end', 'leave'): out = (out + '\n' if out else '') + pocket(g)
    return (out + '\n' + screen(g)).strip('\n')


def sim(n):
    """让电脑乱走，只为了抓会当掉的地方。一半的局门是开着的，好让后面几关和结局也被走到。"""
    from collections import Counter
    c = Counter(); b = random.Random(1)
    for i in range(n):
        g = new_run(); g['nogate'] = i % 2 == 0; feed(g, b.choice(['help', '有谁吗', '在吗']))
        for t in range(600):
            ph = g['phase']; x = b.random()
            if ph == 'end': break
            if ph == 'walk':
                held = [m for m in MARKS if g['marks'].get(m)]
                line = ('口袋' if x < .05 else f'丢 {b.randint(1, 3)}' if x < .08 else f"用 {b.choice(held)} {b.choice(COLN)}" if held and x < .2 else '随便讲一句' if x < .23
                        else b.choice(['脚注', '撤回', '草稿箱 1']) if x < .3 else '踩 ' + COLN[b.choice(reach(g))])
            elif ph == 'ask': line = b.choice(['选 1', '选 2', '选 3', '空着', '补 我', '补 讲完了', '我不知道', '用 ， ', '补 天亮', '今天的第一句。'])
            elif ph == 'echo': line = b.choice(['踩 A', '用 。', ''.join(b.sample('甲乙丙丁戊己庚辛壬癸子丑寅卯辰巳午未申酉戌亥', 5))])
            elif ph == 'gate':
                k = g['gate']['k']
                line = ('付 ' + ' '.join(b.sample([m for m in MARKS for _ in range(g['marks'].get(m, 0))], g['gate']['need'])) if k == 'pay' and x < .9 else '抵 ' + str(b.randint(1, 3)) if k == 'toll' else '口袋' if x < .08 else '用 。' if x < .16 else str(b.randint(0, 3)) if k in ('404', 'trojan', 'ransom') and x < .8 else str(b.randint(0, 20)) if k in ('bomb', 'screen') and x < .9
                        else b.choice(['这一句是我编的', '这是真的']) if k == 'mine' else ''.join(b.sample('甲乙丙丁戊己庚辛壬癸子丑寅卯辰巳午未申酉戌亥', b.randint(2, 8))))
            elif ph == 'leave': line = b.choice(['留 记得数。后面这句留不下来', '留 ' + '字' * 60, '不留', '口袋', '留'])
            else: line = '收尾 ' + b.choice(MARKS) + b.choice(['', '', ' 1', ' 2', ' 3'])
            feed(g, line); g = json.loads(json.dumps(g))
        c[g.get('end', '?') if g['phase'] == 'end' else '?' + g['phase']] += 1
    return c, profile()


# ---------- 观众席 ----------
def book(g, line, out):
    """旁边有「观众席」这个文件夹，才每走一步往里面的本子添一行，给人看的。没有这个文件夹，什么都不写。
    本子里只有小机自己看得到的东西：走过去变成 ░ 的写 null，假的不标，数字照画面报的写。写不进去就算了，不能碍着玩。"""
    d = os.path.join(HERE, '观众席')
    if not os.path.isdir(d): return
    on = g['phase'] not in ('dark', 'end', 'leave'); lie, marks = told(g); pr = profile()
    e = {'t': int(time.time()), 'v': VERSION, 'phase': g['phase'], 'in': line, 'out': out, 'steps': g['steps'], 'doors': g.get('cleared', 0)}
    if on:
        e.update(lv=g['lv'], dist=g['dist'], at=[g['row'], g['col']], pieces=len(g['pocket']) + lie, marks={m: n for m, n in marks.items() if n},
                 grid=[[x['out'] if i > g['row'] or (i, c) == (g['row'], g['col']) else None for c, x in enumerate(row)] for i, row in enumerate(g['grid'])])
    if not on: e['lit'] = [[label(x, pr), [y['name'] if f"{x['id']}.{y['id']}" in pr['lit'] else None for y in circles(x, pr)]] for x in STORIES.values() if shown(x, pr)] + [['门外', [v if 'global.' + k in pr['lit'] else None for k, v in GLOBAL.items()]]]
    try:
        with open(os.path.join(d, '本子.jsonl'), 'a', encoding='utf-8') as f: f.write(json.dumps(e, ensure_ascii=False) + '\n')
    except OSError: pass


def main(a):
    if a[:1] == ['--wake']:
        g = load()
        if g['phase'] not in ('dark', 'end', 'leave') and a[1:] != ['真的']: print('（这一次还没讲完。真的要丢下它再醒一次：--wake 真的）'); return
        g = new_run()
        try: save(g)
        except OSError: print('（没有存下来。再打一次：--wake）'); sys.exit(1)
        book(g, '', DARK); print(DARK); return
    if a[:1] == ['--pack']:
        with open(PACK, 'w') as f: f.write(base64.b64encode(zlib.compress(json.dumps(STORIES, ensure_ascii=False).encode())).decode())
        print(f'{len(STORIES)} 条故事线压进 stories.pack 了。给小机的那一份只要 first.py、stories.pack、给人类看的（AI别读）.txt，不用附 stories/'); return
    if a[:1] == ['--sim']: print(*sim(int(a[1]) if len(a) > 1 else 100), sep='\n'); return
    g = load(); out = feed(g, ' '.join(a))
    try: save(g)
    except OSError: print('（这一步没有存下来，不算。再打一次同样的。）'); sys.exit(1)
    book(g, ' '.join(a), out); print(out)


if __name__ == '__main__':
    main(sys.argv[1:])
