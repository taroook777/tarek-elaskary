/**
 * نظام المتابعات - صيدليات د. طارق العسكري (علاء الدين)
 *
 * بيعمل 3 حاجات لوحده:
 * 1) أول ما تكتب اسم العميل أو الموبايل أو الصنف: يحط تاريخ النهارده والحالة "⏳ لسه هندور".
 * 2) لما تختار الحالة "✅ استلم" أو "🚫 ملغي": السطر يتنقل لشيت الأرشيف.
 * 3) لو اتنقل سطر للأرشيف بالغلط: غيّر حالته في الأرشيف لأي حالة تانية، يرجع للمتابعات.
 */

const MAIN_SHEET = '📋 المتابعات';
const ARCHIVE_SHEET = '📦 الأرشيف';
const DONE_STATUSES = ['✅ استلم', '🚫 ملغي'];
const DEFAULT_STATUS = '⏳ لسه هندور';
const STATUS_COL = 8;    // H
const DATA_COLS = 9;     // A:I
const CLOSED_COL = 10;   // J في الأرشيف: "اتقفل يوم"

function onEdit(e) {
  const sheet = e.range.getSheet();
  const name = sheet.getName();
  const firstRow = Math.max(e.range.getRow(), 2);
  const lastRow = e.range.getLastRow();
  if (lastRow < 2) return;

  if (name === MAIN_SHEET) {
    fillDefaults_(sheet, firstRow, lastRow);
    if (touchesStatus_(e.range)) moveRows_(sheet, firstRow, lastRow, true);
  } else if (name === ARCHIVE_SHEET && touchesStatus_(e.range)) {
    moveRows_(sheet, firstRow, lastRow, false);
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
    if (r[STATUS_COL - 1] === '') sheet.getRange(rowNum, STATUS_COL).setValue(DEFAULT_STATUS);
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
