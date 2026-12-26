(() => {
'use strict';
const $ = id => document.getElementById(id);
$('theme').addEventListener('change', e => document.documentElement.dataset.theme=e.target.value);
$('density').addEventListener('change', e => document.documentElement.dataset.density=e.target.value);
let operations=0;
$('primary-demo').addEventListener('click', ()=>$('button-result').textContent=`Lần ${++operations}: Đã chạy thao tác mẫu (không lưu dữ liệu thật).`);
function validateEmail(){const ok=$('email').validity.valid;$('email-error').hidden=ok;$('email').setAttribute('aria-invalid',String(!ok));$('email').setAttribute('aria-describedby',ok?'email-help':'email-help email-error');return ok;}
$('email').addEventListener('blur',()=>{if($('email').value)validateEmail();});
$('email').addEventListener('input',()=>{if($('email').getAttribute('aria-invalid')==='true')validateEmail();});
$('form').addEventListener('submit',e=>{e.preventDefault();if(!validateEmail()){$('form-status').textContent='Kiểm tra trường email.';$('email').focus();return;}$('form-status').textContent='Email hợp lệ trong demo; chưa gửi dữ liệu.';});
const fold = text => text.normalize('NFD').replace(/\p{M}/gu,'').toLocaleLowerCase('vi').replace(/đ/g,'d').trim().replace(/\s+/g,' ');
function filter(){const q=fold($('search').value);let count=0;for(const row of $('rows').rows){row.hidden=!fold(row.dataset.name).includes(q);if(!row.hidden)count++;}$('empty').hidden=count!==0;$('search-status').textContent=`${count} kết quả mẫu`;}
$('search').addEventListener('input',filter);$('clear').addEventListener('click',()=>{$('search').value='';filter();$('search').focus();});
let trigger=null,confirmAction=null;
function openModal(source,title,desc,action=null,danger=false){trigger=source;confirmAction=action;$('modal-title').textContent=title;$('modal-desc').textContent=desc;$('modal-confirm').hidden=!action;$('modal-confirm').className=danger?'danger':'primary';$('modal-cancel').textContent=action?'Hủy':'Đóng';$('modal-fields').hidden=!!action;$('modal').showModal();$('modal-cancel').focus();}
$('dialog-open').addEventListener('click',e=>openModal(e.currentTarget,'Chi tiết demo','Đây là cửa sổ mẫu; Escape hoặc Đóng để quay lại.'));
$('remove-open').addEventListener('click',e=>openModal(e.currentTarget,'Xóa bản ghi mẫu?','Chỉ mô phỏng xác nhận; không có dữ liệu thật bị xóa.',()=>$('button-result').textContent='Đã xác nhận mô phỏng xóa.',true));
$('modal-cancel').addEventListener('click',()=>$('modal').close());$('modal-confirm').addEventListener('click',()=>{if(confirmAction)confirmAction();$('modal').close();});
// RSP-006: Safari on a phone lays the keyboard over the page and slides the page; the dialog stays whole in what is left.
// A zoomed page has a smaller visual viewport too: nothing changes there, nor without a keyboard.
const seen=window.visualViewport;
function followKeyboard(){const start=seen.offsetTop,end=window.innerHeight-start-seen.height,up=seen.scale===1&&start+end>1,style=$('modal').style;style.insetBlock=up?`${start}px ${end}px`:'';style.maxHeight=up?`calc(100% - ${start+end}px)`:'';}
if(seen)for(const type of ['resize','scroll'])seen.addEventListener(type,followKeyboard);
// Native dialog makes outside content inert. Wrap all visible tabbable controls,
// not only buttons; restore to the opener if it still exists, otherwise main.
function tabbables(dialog) {
  return [...dialog.querySelectorAll('a[href], button, input, select, textarea, [tabindex]')].filter(el => el.tabIndex >= 0 && !el.disabled && !el.closest('[hidden],[inert]') && el.getClientRects().length);
}
$('modal').addEventListener('keydown', e => {
  if (e.key !== 'Tab') return;
  const items = tabbables($('modal'));
  if (!items.length) { e.preventDefault(); $('modal').focus(); return; }
  const first=items[0], last=items[items.length-1];
  if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
  else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
});
$('modal').addEventListener('close', () => {
  if (trigger && trigger.isConnected && !trigger.disabled && trigger.getClientRects().length) trigger.focus();
  else $('main').focus();
  trigger=null; confirmAction=null;
});
const initial=$('draft').value;let approved=false;
// An approval covers the approved text only: any edit withdraws it.
$('draft').addEventListener('input',()=>{if(approved){approved=false;$('draft-status').textContent='Nội dung đã đổi, cần duyệt lại. Chưa gửi.';}});
$('draft-reset').addEventListener('click',()=>{$('draft').value=initial;approved=false;$('draft-status').textContent='Đã đặt lại nội dung mẫu.';});
$('approve-open').addEventListener('click',e=>{if(!$('draft').value.trim()){$('draft-status').textContent='Bản nháp đang trống.';$('draft').focus();return;}openModal(e.currentTarget,'Duyệt bản nháp?','Nội dung sẽ chỉ được đánh dấu duyệt trong demo, không gửi khách hàng.',()=>{approved=true;$('draft-status').textContent='Đã duyệt bản nháp mẫu. Chưa gửi.';});});
$('option').addEventListener('change',()=>{const fmt=new Intl.NumberFormat('vi-VN',{style:'currency',currency:'VND'});$('option-price').textContent=fmt.format(Number($('option').value));$('total').value=fmt.format(500000+Number($('option').value));$('quote-status').textContent='';});
$('quote').addEventListener('click',()=>$('quote-status').textContent='Giá dự kiến trong demo; chưa xác nhận từ server.');

})();
