# ...existing code...
import streamlit as st
from itertools import permutations, product
from typing import List, Tuple
import json
import string

st.set_page_config(page_title="순열 계산기 (드래그·그룹)", layout="wide")
st.title("순열 순서 계산기 — 드래그로 묶기/배치")
st.write("왼쪽 스크롤에서 알파벳을 끌어와 우측 작업영역에 배치하세요. 글자를 다른 글자 위에 놓으면 둘이 묶여 하나의 박스가 됩니다. 완료 후 '저장 & 계산'을 누르세요.")

# number of items selector
n_items = st.slider("항목 수 (A부터 순서대로)", min_value=2, max_value=26, value=6)
letters = list(string.ascii_uppercase[:n_items])

# If user returned from JS save, it will be encoded in query params
params = st.experimental_get_query_params()
units_param = params.get("units", [None])[0]  # expected JSON string or None

# show interactive HTML drag/group UI
html = f"""
<link href="https://cdn.jsdelivr.net/npm/sortablejs@1.15.0/Sortable.min.css" rel="stylesheet">
<style>
  .container {{ display:flex; gap:24px; }}
  .panel {{ border:1px solid #ccc; padding:12px; border-radius:8px; width:45%; min-height:240px; }}
  .palette {{ max-height:360px; overflow:auto; padding:6px; border:1px dashed #ddd; }}
  .letter, .box {{ padding:8px 12px; margin:6px 0; background:#f5f5f5; border-radius:6px; cursor:grab; user-select:none; }}
  .box-members {{ display:flex; gap:6px; flex-wrap:wrap; }}
  .member {{ background:#e0f7fa; padding:4px 8px; border-radius:4px; font-weight:600; }}
  .workspace {{ min-height:120px; padding:6px; border:1px dashed #ddd; }}
  .btn {{ margin-top:8px; padding:8px 12px; border-radius:6px; border: none; background:#0366d6; color:white; cursor:pointer; }}
</style>

<div class="container">
  <div class="panel" id="left">
    <h4>스크롤로 알파벳 불러오기 (끌어서 우측에 놓으세요)</h4>
    <div class="palette" id="palette" data-n="{n_items}"></div>
  </div>

  <div class="panel" id="right">
    <h4>작업영역 (박스 위나 글자 위에 드롭하면 합쳐집니다)</h4>
    <div class="workspace" id="workspace"></div>
    <button class="btn" id="saveBtn">저장 & 계산</button>
    <div style="margin-top:8px;color:#666;font-size:13px;">저장하면 페이지가 새로고침되며 그룹/순서가 반영됩니다.</div>
  </div>
</div>

<script src="https://cdn.jsdelivr.net/npm/sortablejs@1.15.0/Sortable.min.js"></script>
<script>
  const palette = document.getElementById('palette');
  const workspace = document.getElementById('workspace');
  const N = parseInt(palette.getAttribute('data-n'), 10);
  const ITEM_HEIGHT = 44; // approx each letter item's height including margin

  // create letter element
  function makeLetterEl(ch) {{
    const div = document.createElement('div');
    div.className = 'letter';
    div.setAttribute('data-letter', ch);
    div.draggable = true;
    div.textContent = ch;
    // dragstart for letters
    div.addEventListener('dragstart', (e) => {{
      e.dataTransfer.setData('text/plain', ch);
      e.dataTransfer.effectAllowed = 'move';
    }});
    // allow dropping another letter onto this letter (to form a group)
    div.addEventListener('dragover', (e) => {{ e.preventDefault(); }});
    div.addEventListener('drop', (e) => {{
      e.preventDefault();
      const src = e.dataTransfer.getData('text/plain');
      if (!src || src === ch) return;
      // when dropped onto a letter in palette: create box in workspace combining target and src
      // remove both from palette if present, and add boxed unit to workspace
      // prefer order [target, src]
      // remove source and target elements from palette if present
      const existingSrc = document.querySelector('.letter[data-letter="'+src+'"]');
      const existingTgt = document.querySelector('.letter[data-letter="'+ch+'"]');
      if (existingTgt) existingTgt.remove();
      if (existingSrc) existingSrc.remove();
      // create box in workspace
      const box = createBox([ch, src]);
      box.classList.add('in-workspace');
      workspace.appendChild(box);
    }});
    return div;
  }}

  // helper to create a box element (unit)
  function createBox(members) {{
    const box = document.createElement('div');
    box.className = 'box';
    box.setAttribute('data-members', JSON.stringify(members));
    const memberRow = document.createElement('div');
    memberRow.className = 'box-members';
    members.forEach(m => {{
      const span = document.createElement('div');
      span.className = 'member';
      span.textContent = m;
      memberRow.appendChild(span);
    }});
    box.appendChild(memberRow);

    // allow dropping letters onto box to merge
    box.addEventListener('dragover', (e) => {{ e.preventDefault(); }});
    box.addEventListener('drop', (e) => {{
      e.preventDefault();
      const letter = e.dataTransfer.getData('text/plain');
      if (!letter) return;
      let members = JSON.parse(box.getAttribute('data-members'));
      if (!members.includes(letter)) members.push(letter);
      box.setAttribute('data-members', JSON.stringify(members));
      // update visuals
      const row = box.querySelector('.box-members');
      const span = document.createElement('div');
      span.className = 'member';
      span.textContent = letter;
      row.appendChild(span);
      // remove original from palette if exists
      const orig = document.querySelector('.letter[data-letter="'+letter+'"]');
      if (orig) orig.remove();
      // also remove any letter elements left in workspace
      const palWs = document.querySelectorAll('.letter[data-letter="'+letter+'"].in-workspace');
      palWs.forEach(e => e.remove());
    }});

    // allow dragging entire box (to reorder)
    box.setAttribute('draggable', 'true');
    box.addEventListener('dragstart', (e) => {{
      e.dataTransfer.setData('application/x-box', box.getAttribute('data-members'));
      e.dataTransfer.effectAllowed = 'move';
    }});
    return box;
  }}

  // lazy-load palette content based on scroll position
  function renderPalette(count) {{
    palette.innerHTML = '';
    for (let i = 0; i < count; i++) {{
      const ch = String.fromCharCode(65 + i); // A=65
      // skip if already placed in workspace
      if (document.querySelector('.member') && Array.from(document.querySelectorAll('.member')).some(m => m.textContent === ch)) {{
        continue;
      }}
      palette.appendChild(makeLetterEl(ch));
    }}
  }}

  // initial render: show as many as fit in view
  function initialLoad() {{
    const visibleEstimate = Math.max(1, Math.floor(palette.clientHeight / ITEM_HEIGHT));
    const count = Math.min(N, visibleEstimate);
    renderPalette(count);
  }}

  palette.addEventListener('scroll', () => {{
    // determine how many items should be visible by scroll position
    const visibleNow = Math.min(N, Math.max(1, Math.ceil((palette.scrollTop + palette.clientHeight) / ITEM_HEIGHT)));
    renderPalette(visibleNow);
  }});

  // also resize-aware: if palette height changes, render accordingly
  window.addEventListener('resize', () => {{
    const visibleEstimate = Math.max(1, Math.floor(palette.clientHeight / ITEM_HEIGHT));
    renderPalette(Math.min(N, visibleEstimate));
  }});

  // drag letters from palette to workspace (creating new box)
  workspace.addEventListener('dragover', (e) => {{ e.preventDefault(); }});
  workspace.addEventListener('drop', (e) => {{
    e.preventDefault();
    const letter = e.dataTransfer.getData('text/plain');
    const boxData = e.dataTransfer.getData('application/x-box');
    if (boxData) {{
      // dragging whole box (do nothing special, letting Sortable handle ordering)
      return;
    }}
    if (!letter) return;
    // create a new box with single member (if not already present in workspace as member)
    // remove from palette
    const orig = document.querySelector('.letter[data-letter="'+letter+'"]');
    if (orig) orig.remove();
    const box = createBox([letter]);
    box.classList.add('in-workspace');
    workspace.appendChild(box);
  }});

  // allow removing a member from a box by clicking the member (returns it to palette)
  document.addEventListener('click', (e) => {{
    if (e.target && e.target.classList.contains('member')) {{
      const member = e.target.textContent;
      // remove from its box
      const box = e.target.closest('.box');
      let members = JSON.parse(box.getAttribute('data-members'));
      members = members.filter(m => m !== member);
      box.setAttribute('data-members', JSON.stringify(members));
      e.target.remove();
      // add back to palette if not present and within N
      if (!document.querySelector('.letter[data-letter="'+member+'"]') && member.charCodeAt(0) - 65 < N) {{
        const div = makeLetterEl(member);
        palette.appendChild(div);
      }}
      // if box emptied, remove box
      if (members.length === 0) box.remove();
    }}
  }});

  // make workspace sortable for boxes
  new Sortable(workspace, {{
    animation: 150,
    ghostClass: 'sortable-ghost'
  }});

  // Save button: serialize workspace boxes into JSON and reload with query param
  document.getElementById('saveBtn').addEventListener('click', () => {{
    const boxes = Array.from(workspace.querySelectorAll('.box'));
    const units = boxes.map(b => JSON.parse(b.getAttribute('data-members')));
    // also append any remaining letters still in palette? (left singletons not placed)
    const remaining = Array.from(palette.querySelectorAll('.letter')).map(l => l.getAttribute('data-letter'));
    // we will output units followed by remaining singletons in order they appear
    const finalUnits = units.concat(remaining.map(r => [r]));
    const s = encodeURIComponent(JSON.stringify(finalUnits));
    // append n to preserve item count
    const n = {n_items};
    window.location.search = '?units=' + s + '&n=' + n;
  }});

  // initialize
  initialLoad();
</script>
"""

st.components.v1.html(html, height=520)

# Build units from query param if present, else default: all singletons (not placed)
units = None
if units_param:
    try:
        parsed = json.loads(units_param)
        # validate parsed is list of lists of letters and only contains letters A.. as allowed
        allowed = set(letters)
        validated = []
        used = set()
        for u in parsed:
            if not isinstance(u, list) or not u:
                raise ValueError("단위 형식이 올바르지 않습니다.")
            for ch in u:
                if ch not in allowed:
                    raise ValueError(f"허용되지 않는 항목: {ch}")
                if ch in used:
                    raise ValueError(f"항목이 중복되었습니다: {ch}")
                used.add(ch)
            validated.append(tuple(u))
        # append any missing letters as singletons (preserve alphabetic order)
        for ch in letters:
            if ch not in used:
                validated.append((ch,))
        units = validated
    except Exception as e:
        st.error("그룹 파싱 실패: " + str(e))
        st.stop()
else:
    # default: all singletons
    units = [(c,) for c in letters]

# ...existing code...
def expand_unit(unit: Tuple[str], internal_perm: bool) -> List[List[str]]:
    if len(unit) == 1:
        return [[unit[0]]]
    from itertools import permutations as _perm
    if internal_perm:
        return [list(p) for p in _perm(unit)]
    else:
        return [list(unit)]

def generate_permutations(units: List[Tuple[str]], internal_perm: bool, max_show: int):
    n = len(units)
    from itertools import permutations as _perm, product as _product
    seen = set()
    total = 0
    examples = []
    for perm_units in _perm(units):
        expansions = [expand_unit(u, internal_perm) for u in perm_units]
        for prod in _product(*expansions):
            flat = [x for part in prod for x in part]
            tup = tuple(flat)
            if tup in seen:
                continue
            seen.add(tup)
            total += 1
            if len(examples) < max_show:
                examples.append(flat)
    return total, examples

# options: allow internal permutations of grouped members
internal_perm = st.checkbox("묶음 내부 순서도 바뀌어도 됨", value=True)
max_show = st.number_input("표시할 예시 개수", min_value=1, max_value=500, value=20)

try:
    total, examples = generate_permutations(units, internal_perm, int(max_show))
    st.success(f"가능한 전체 경우의 수: {total}")
    # visualize current top-level units as boxes
    vis_html = "<div style='display:flex;gap:8px;flex-wrap:wrap;margin-top:8px;'>"
    for u in units:
        if len(u) == 1:
            vis_html += f"<div style='padding:10px 14px;border:1px solid #999;border-radius:8px;background:#fafafa;font-weight:600'>{u[0]}</div>"
        else:
            members = "".join(f"<span style='display:inline-block;padding:4px 8px;margin:2px;background:#e8f5e9;border-radius:6px;font-weight:600'>{m}</span>" for m in u)
            vis_html += f"<div style='padding:8px;border:1px solid #888;border-radius:10px;background:#fffbe6'>{members}</div>"
    vis_html += "</div>"
    st.markdown(vis_html, unsafe_allow_html=True)
    st.write(f"현재 상위 단위(박스) 개수: {len(units)}")
    st.write("예시(최대 {0}개):".format(max_show))
    for i, ex in enumerate(examples, start=1):
        st.text(f"{i}. " + ", ".join(ex))
except Exception as e:
    st.error(str(e))
# ...existing code...