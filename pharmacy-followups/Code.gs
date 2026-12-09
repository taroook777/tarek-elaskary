/**
 * نظام المتابعات - صيدليات د. طارق العسكري (علاء الدين)
 *
 * بيعمل 3 حاجات لوحده:
 * 1) أول ما تكتب اسم العميل أو الموبايل أو الصنف: يحط تاريخ النهارده.
 * 2) لما تختار الحالة "✅ استلم" أو "🚫 ملغي": السطر يتنقل لشيت الأرشيف.
 * 3) لو اتنقل سطر للأرشيف بالغلط: غيّر حالته في الأرشيف لأي حالة تانية، يرجع للمتابعات.
 */

const MAIN_SHEET = '📋 المتابعات';
const ARCHIVE_SHEET = '📦 الأرشيف';
const DONE_STATUSES = ['✅ استلم', '🚫 ملغي'];
const STATUS_COL = 7;    // G
const DATA_COLS = 8;     // A:H
const CLOSED_COL = 9;    // I في الأرشيف: "اتقفل يوم"

function onEdit(e) {
  const sheet = e.range.getSheet();
  const name = sheet.getName();
  const firstRow = Math.max(e.range.getRow(), 2);
  const lastRow = e.range.getLastRow();
  if (lastRow < 2) return;

  if (name === MAIN_SHEET) {
    fillDefaults_(sheet, firstRow, lastRow);
    convertImageLinks_(sheet, e.range);
    if (touchesStatus_(e.range)) moveRows_(sheet, firstRow, lastRow, true);
  } else if (name === ARCHIVE_SHEET && touchesStatus_(e.range)) {
    moveRows_(sheet, firstRow, lastRow, false);
  }
}

// لو اتلزق لينك صورة (نسخ عنوان الصورة من جوجل) في عمود 📷، يتحول لصورة جوه الخانة
const IMAGE_COL = 5;     // E
function convertImageLinks_(sheet, range) {
  if (range.getColumn() > IMAGE_COL || range.getLastColumn() < IMAGE_COL) return;
  const first = Math.max(range.getRow(), 2);
  for (let row = first; row <= range.getLastRow(); row++) {
    const cell = sheet.getRange(row, IMAGE_COL);
    const v = cell.getValue();
    if (typeof v !== 'string') continue;
    const link = v.trim();
    if (!/^(https?:\/\/|data:image\/)/i.test(link)) continue;
    try {
      cell.setValue(SpreadsheetApp.newCellImage().setSourceUrl(link).setAltTextTitle('صورة الصنف').build());
    } catch (err) {
      sheet.getParent().toast('اللينك ده مش لينك صورة. جرب كليك يمين على الصورة ← نسخ عنوان الصورة', '📷', 6);
    }
  }
}

function touchesStatus_(range) {
  return range.getColumn() <= STATUS_COL && range.getLastColumn() >= STATUS_COL;
}

function fillDefaults_(sheet, firstRow, lastRow) {
  const rows = sheet.getRange(firstRow, 1, lastRow - firstRow + 1, DATA_COLS).getValues();
  rows.forEach((r, i) => {
    const hasData = r[1] !== '' || r[2] !== '' || r[3] !== '';
    if (!hasData) return;
    const rowNum = firstRow + i;
    if (r[0] === '') sheet.getRange(rowNum, 1).setValue(new Date());
  });
}

// toArchive=true: من المتابعات للأرشيف. false: من الأرشيف يرجع للمتابعات.
// السطر بيتفضّى وبعدين الشيت بيترتب، فعدد السطور والألوان والقوايم بيفضلوا زي ما هم.
function moveRows_(sheet, firstRow, lastRow, toArchive) {
  const ss = sheet.getParent();
  const target = ss.getSheetByName(toArchive ? ARCHIVE_SHEET : MAIN_SHEET);
  let moved = false;

  for (let row = firstRow; row <= lastRow; row++) {
    const status = sheet.getRange(row, STATUS_COL).getValue();
    if (status === '') continue;
    const isDone = DONE_STATUSES.indexOf(status) !== -1;
    if (toArchive !== isDone) continue;

    const dest = lastDataRow_(target) + 1;
    if (dest > target.getMaxRows()) target.insertRowsAfter(target.getMaxRows(), 200);
    const src = sheet.getRange(row, 1, 1, DATA_COLS);
    src.copyTo(target.getRange(dest, 1), { contentsOnly: true });
    if (toArchive) target.getRange(dest, CLOSED_COL).setValue(new Date());
    src.clearContent();
    if (!toArchive) sheet.getRange(row, CLOSED_COL).clearContent();
    moved = true;
  }

  if (moved) {
    sortByColumn_(sheet, toArchive ? 1 : CLOSED_COL);
    sortByColumn_(target, toArchive ? CLOSED_COL : 1);
  }
}

// ترتيب بالتاريخ والسطور الفاضية تنزل تحت
function sortByColumn_(sheet, col) {
  const width = sheet.getName() === ARCHIVE_SHEET ? CLOSED_COL : DATA_COLS;
  sheet.getRange(2, 1, sheet.getMaxRows() - 1, width).sort({ column: col, ascending: true });
}

// آخر سطر فيه بيانات فعلًا (من غير ما نتلخبط بعمود الواتساب اللي فيه معادلة)
function lastDataRow_(sheet) {
  const values = sheet.getRange(1, 1, sheet.getMaxRows(), 4).getValues();
  for (let i = values.length - 1; i >= 0; i--) {
    if (values[i].some(v => v !== '')) return i + 1;
  }
  return 1;
}

// ===================== 📷 لصق الصور بـ Ctrl+V =====================
// من القايمة اللي فوق: 📷 الصور ← افتح خانة لصق الصور
// اختار أي خانة في سطر العميل، دوس على الخانة الرمادي اللي على الجنب، واعمل Ctrl+V.

function onOpen() {
  SpreadsheetApp.getUi().createMenu('📷 الصور')
    .addItem('افتح خانة لصق الصور', 'showPasteSidebar')
    .addItem('✅ خلي الخانة تفتح لوحدها كل مرة', 'enableAutoOpen')
    .addItem('❌ بطّل الفتح التلقائي', 'disableAutoOpen')
    .addToUi();
}

// بيتعمل مرة واحدة لكل حساب: بعدها الخانة بتفتح لوحدها أول ما الشيت يتفتح
function enableAutoOpen() {
  removeAutoOpenTriggers_();
  ScriptApp.newTrigger('autoOpenSidebar_')
    .forSpreadsheet(SpreadsheetApp.getActive())
    .onOpen()
    .create();
  showPasteSidebar();
  SpreadsheetApp.getActive().toast('من دلوقتي خانة الصور هتفتح لوحدها كل ما تفتح الشيت', '📷 تمام', 6);
}

function disableAutoOpen() {
  removeAutoOpenTriggers_();
  SpreadsheetApp.getActive().toast('الفتح التلقائي اتقفل', '📷', 4);
}

function autoOpenSidebar_() {
  try { showPasteSidebar(); } catch (err) { /* لو حد تاني فتح الشيت من غير صلاحية، نتجاهل */ }
}

function removeAutoOpenTriggers_() {
  ScriptApp.getProjectTriggers()
    .filter(t => t.getHandlerFunction() === 'autoOpenSidebar_')
    .forEach(t => ScriptApp.deleteTrigger(t));
}

function showPasteSidebar() {
  const html = HtmlService.createHtmlOutput(PASTE_HTML_).setTitle('📷 لصق صورة');
  SpreadsheetApp.getUi().showSidebar(html);
}

// بتتنادي من الخانة اللي على الجنب: بتحط الصورة في عمود 📷 (E) في السطر المختار
function insertPastedImage(source) {
  const sheet = SpreadsheetApp.getActiveSheet();
  if (sheet.getName() !== MAIN_SHEET) throw new Error('افتح شيت المتابعات الأول');
  const row = sheet.getActiveRange().getRow();
  if (row < 2) throw new Error('اختار سطر العميل الأول');
  const image = SpreadsheetApp.newCellImage().setSourceUrl(source).setAltTextTitle('صورة الصنف').build();
  sheet.getRange(row, 5).setValue(image);
  return row;
}

// بيجهز لينك واتساب للسطر اللي البنت واقفة عليه (بيتنادي من الخانة اللي على الجنب)
function getWhatsAppForSelection() {
  const sheet = SpreadsheetApp.getActiveSheet();
  if (sheet.getName() !== MAIN_SHEET) throw new Error('افتح شيت المتابعات الأول');
  const row = sheet.getActiveRange().getRow();
  if (row < 2) throw new Error('اختار سطر العميل الأول');
  const v = sheet.getRange(row, 1, 1, 4).getDisplayValues()[0];
  const name = v[1].trim() || 'العميل';
  const item = v[3].trim() || 'الصنف بتاع حضرتك';
  const phone = v[2].replace(/\D/g, '').replace(/^0/, '20');
  if (phone.length < 11) throw new Error('رقم الموبايل في السطر ده ناقص أو فاضي');
  const text = [
    'أهلاً أستاذ/ة ' + name,
    'مع حضرتك صيدليات د. طارق العسكري (علاء الدين)',
    'بنبلّغ حضرتك إن ' + item + ' وصل الصيدلية',
    'تحب نبعتهولك إمتى؟'
  ].join('\n');
  return { row: row, name: name, url: 'https://web.whatsapp.com/send?phone=' + phone + '&text=' + encodeURIComponent(text) };
}

const PASTE_HTML_ = `
<style>
  body { font-family: Cairo, Arial, sans-serif; direction: rtl; margin: 0; padding: 12px; min-height: 100vh; box-sizing: border-box; color: #0f4c5c; }
  #box { border: 3px dashed #0f4c5c; border-radius: 14px; height: 190px; display: flex;
         align-items: center; justify-content: center; text-align: center; font-size: 17px;
         background: #eef7f7; cursor: pointer; outline: none; transition: background .2s, transform .2s; }
  #box:focus { background: #d9f2ec; border-color: #12895a; transform: scale(1.02); }
  #box.busy { background: #fff4c2; }
  #msg { margin-top: 14px; font-size: 15px; min-height: 44px; text-align: center; }
  ol { font-size: 13px; color: #555; padding-right: 18px; line-height: 1.9; }
  #wa { width: 100%; padding: 14px; font-size: 18px; font-family: inherit; font-weight: bold; color: #fff;
        background: #25d366; border: none; border-radius: 14px; cursor: pointer; }
  #wa:hover { background: #1ebe5a; }
  #who { margin: 8px 0 18px; font-size: 14px; text-align: center; min-height: 20px; }
  hr { border: none; border-top: 1px solid #ddd; margin: 0 0 16px; }
</style>
<button id="wa">💬 ابعت واتساب</button>
<div id="who">حرّك الماوس هنا عشان تشوف اسم العميل</div>
<hr>
<div id="box" tabindex="0">📋<br>دوس هنا<br>وبعدين <b>Ctrl + V</b></div>
<div id="msg"></div>
<ol>
  <li>اختار أي خانة في سطر العميل</li>
  <li>دوس على المربع اللي فوق</li>
  <li>Ctrl + V (أو اسحب الصورة جوه المربع)</li>
</ol>
<script>
  const box = document.getElementById('box'), msg = document.getElementById('msg');
  box.focus();
  function show(t) { msg.innerHTML = t; }
  function send(src) {
    box.classList.add('busy'); show('⏳ بنحط الصورة...');
    google.script.run
      .withSuccessHandler(r => { box.classList.remove('busy'); show('✅ الصورة اتحطت في سطر ' + r); box.focus(); })
      .withFailureHandler(e => { box.classList.remove('busy'); show('❌ ' + e.message); })
      .insertPastedImage(src);
  }
  // بنصغّر الصورة قبل ما نبعتها عشان تبقى خفيفة
  function fromFile(file) {
    const reader = new FileReader();
    reader.onload = () => {
      const img = new Image();
      img.onload = () => {
        const max = 500, k = Math.min(1, max / Math.max(img.width, img.height));
        const c = document.createElement('canvas');
        c.width = Math.round(img.width * k); c.height = Math.round(img.height * k);
        const g = c.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height);
        g.drawImage(img, 0, 0, c.width, c.height);
        send(c.toDataURL('image/jpeg', 0.8));
      };
      img.src = reader.result;
    };
    reader.readAsDataURL(file);
  }
  function handle(data) {
    const files = [...(data.files || [])].filter(f => f.type.startsWith('image/'));
    if (files.length) return fromFile(files[0]);
    const items = [...(data.items || [])].filter(i => i.type.startsWith('image/'));
    if (items.length) return fromFile(items[0].getAsFile());
    const url = (data.getData('text/uri-list') || data.getData('text/plain') || '').trim();
    if (/^https?:\\/\\//.test(url)) return send(url);
    show('❌ مفيش صورة. اعمل كليك يمين على الصورة ← نسخ الصورة، وجرب تاني');
  }
  // ===== واتساب في نفس التاب =====
  const wa = document.getElementById('wa'), who = document.getElementById('who');
  let info = null, loading = false;
  function refresh() {
    loading = true;
    google.script.run
      .withSuccessHandler(i => { info = i; loading = false; who.textContent = 'للعميل: ' + i.name + ' (سطر ' + i.row + ')'; })
      .withFailureHandler(e => { info = null; loading = false; who.textContent = '⚠️ ' + e.message; })
      .getWhatsAppForSelection();
  }
  document.body.addEventListener('mouseenter', refresh);
  window.addEventListener('focus', refresh);
  wa.addEventListener('click', () => {
    if (info && !loading) {
      window.open(info.url, 'pharmacy_whatsapp');
      who.textContent = '✅ فتحنا شات ' + info.name;
      return;
    }
    const w = window.open('', 'pharmacy_whatsapp');
    google.script.run
      .withSuccessHandler(i => {
        info = i; who.textContent = '✅ فتحنا شات ' + i.name;
        if (w) { w.location.href = i.url; } else { window.open(i.url, 'pharmacy_whatsapp'); }
      })
      .withFailureHandler(e => { who.textContent = '⚠️ ' + e.message; })
      .getWhatsAppForSelection();
  });

  document.addEventListener('paste', e => { e.preventDefault(); handle(e.clipboardData); });
  box.addEventListener('dragover', e => { e.preventDefault(); box.focus(); });
  box.addEventListener('drop', e => { e.preventDefault(); handle(e.dataTransfer); });
</script>`;
