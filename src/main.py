import os
import sys
import uuid
import logging
import threading
from telebot import types
import config
from database import db, load_db, save_db, get_user, set_user_state
from locales import t
from bot_handlers import bot, send_welcome, send_inline_main_menu, handle_callback_user, get_lang, send_language_selection
from admin_handlers import handle_admin_callback

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
logger = logging.getLogger(__name__)

# ─────────────────────────────────────────
# Admin callback prefixes (all exact/specific)
# ─────────────────────────────────────────
ADMIN_PREFIXES = (
    'admin_', 'menu_admin',
    'delprod_', 'delfaq_',
    'approve_', 'reject_',
    'editname_prod_', 'editprice_prod_',
    'editdesc_prod_', 'editcontent_prod_',
    'editq_faq_', 'edita_faq_',
    'adminuser_add_', 'adminuser_sub_',
    'admin_cfg_',
)

def is_admin_callback(data):
    return any(data.startswith(p) or data == p for p in ADMIN_PREFIXES)

# ─────────────────────────────────────────
# /start
# ─────────────────────────────────────────
@bot.message_handler(commands=['start'])
def on_start(message):
    uid = message.from_user.id
    u = get_user(uid)

    # Handle referral link
    if ' ' in message.text:
        inviter_id = message.text.split(' ')[1]
        if inviter_id.isdigit() and int(inviter_id) != uid and not u.get('invited_by'):
            u['invited_by'] = int(inviter_id)
            inviter = get_user(inviter_id)
            inviter['invites'] += 1
            save_db()

    # Bug #1 fixed: show language prompt for users with no language set
    if not u.get('lang') or u['lang'] not in ('en', 'fa'):
        set_user_state(uid, 'IDLE')
        send_language_selection(message.chat.id)
        return

    set_user_state(uid, 'IDLE')
    send_welcome(message.chat.id, uid)

# ─────────────────────────────────────────
# /cancel — escape any FSM state
# ─────────────────────────────────────────
@bot.message_handler(commands=['cancel'])
def on_cancel(message):
    uid = message.from_user.id
    set_user_state(uid, 'IDLE')
    bot.send_message(message.chat.id, "✅ Action cancelled.")

# ─────────────────────────────────────────
# All messages
# ─────────────────────────────────────────
@bot.message_handler(func=lambda m: True)
def on_message(message):
    uid = message.from_user.id
    chat_id = message.chat.id
    u = get_user(uid)
    state = u.get('state', 'IDLE')
    l = get_lang(uid)
    text = message.text or ''

    # Global keyboard catches
    if text in [t('en', 'btn_main_menu'), t('fa', 'btn_main_menu')]:
        set_user_state(uid, 'IDLE')
        send_inline_main_menu(chat_id, uid)
        return

    if text in [t('en', 'btn_restart'), t('fa', 'btn_restart')]:
        set_user_state(uid, 'IDLE')
        send_welcome(chat_id, uid)
        return

    # ── IDLE ──────────────────────────────
    if state == 'IDLE':
        return  # Ignore stray messages silently

    # ── RECEIPT FLOW ──────────────────────
    elif state == 'WAIT_RECEIPT_AMOUNT':
        # Bug #3 fixed: ask amount first, then receipt ID
        if not text.replace('.', '', 1).isdigit():
            return bot.send_message(chat_id, "❌ Please enter a number only (e.g. 50):")
        set_user_state(uid, 'WAIT_RECEIPT', {'amount': text})
        bot.send_message(chat_id, t(l, 'enter_receipt'))

    elif state == 'WAIT_RECEIPT':
        amount = u.get('temp_data', {}).get('amount', '?')
        set_user_state(uid, 'IDLE')
        bot.send_message(chat_id, t(l, 'receipt_submitted'))
        if config.ADMIN_ID:
            mk = types.InlineKeyboardMarkup()
            mk.row(
                types.InlineKeyboardButton(f"✅ Approve ${amount}", callback_data=f"approve_{uid}_{amount}"),
                types.InlineKeyboardButton("❌ Reject", callback_data=f"reject_{uid}")
            )
            user_name = message.from_user.username or message.from_user.first_name or str(uid)
            bot.send_message(
                config.ADMIN_ID,
                f"🧾 *New Receipt*\n👤 User: @{user_name} (`{uid}`)\n💰 Amount: *${amount}*\n📄 Receipt ID: `{text}`",
                reply_markup=mk,
                parse_mode='Markdown'
            )

    # ── ADMIN PRODUCT FSM ─────────────────
    elif state == 'WAIT_PROD_NAME':
        u['temp_data']['name'] = text
        set_user_state(uid, 'WAIT_PROD_DESC', u['temp_data'])
        bot.send_message(chat_id, "📄 Enter product description:")

    elif state == 'WAIT_PROD_DESC':
        u['temp_data']['description'] = text
        set_user_state(uid, 'WAIT_PROD_PRICE', u['temp_data'])
        bot.send_message(chat_id, "💵 Enter product price (numbers only):")

    elif state == 'WAIT_PROD_PRICE':
        if not text.isdigit():
            return bot.send_message(chat_id, "❌ Numbers only. Try again:")
        u['temp_data']['price'] = float(text)
        set_user_state(uid, 'WAIT_PROD_CONTENT', u['temp_data'])
        bot.send_message(chat_id, t(l, 'enter_product_content'))

    elif state == 'WAIT_PROD_CONTENT':
        pid = str(uuid.uuid4())[:8]
        db['products'][pid] = {
            'name': u['temp_data']['name'],
            'description': u['temp_data'].get('description', ''),
            'price': u['temp_data']['price'],
            'content': text
        }
        save_db()
        set_user_state(uid, 'IDLE')
        bot.send_message(chat_id, "✅ Product saved!")

    elif state == 'WAIT_PROD_EDIT_NAME':
        pid = u['temp_data']['pid']
        if pid in db['products']:
            db['products'][pid]['name'] = text
            save_db()
        set_user_state(uid, 'IDLE')
        bot.send_message(chat_id, "✅ Name updated!")

    elif state == 'WAIT_PROD_EDIT_PRICE':
        if not text.isdigit():
            return bot.send_message(chat_id, "❌ Numbers only.")
        pid = u['temp_data']['pid']
        if pid in db['products']:
            db['products'][pid]['price'] = float(text)
            save_db()
        set_user_state(uid, 'IDLE')
        bot.send_message(chat_id, "✅ Price updated!")

    elif state == 'WAIT_PROD_EDIT_DESC':
        pid = u['temp_data']['pid']
        if pid in db['products']:
            db['products'][pid]['description'] = text
            save_db()
        set_user_state(uid, 'IDLE')
        bot.send_message(chat_id, "✅ Description updated!")

    elif state == 'WAIT_PROD_EDIT_CONTENT':
        pid = u['temp_data']['pid']
        if pid in db['products']:
            db['products'][pid]['content'] = text
            save_db()
        set_user_state(uid, 'IDLE')
        bot.send_message(chat_id, "✅ Content updated!")

    # ── ADMIN FAQ FSM ─────────────────────
    elif state == 'WAIT_FAQ_Q':
        u['temp_data']['q'] = text
        set_user_state(uid, 'WAIT_FAQ_A', u['temp_data'])
        bot.send_message(chat_id, "📝 Enter answer:")

    elif state == 'WAIT_FAQ_A':
        fid = str(uuid.uuid4())[:8]
        db['faqs'][fid] = {'q': u['temp_data']['q'], 'a': text}
        save_db()
        set_user_state(uid, 'IDLE')
        bot.send_message(chat_id, "✅ FAQ saved!")

    elif state == 'WAIT_FAQ_EDIT_Q':
        fid = u['temp_data']['fid']
        if fid in db['faqs']:
            db['faqs'][fid]['q'] = text
            save_db()
        set_user_state(uid, 'IDLE')
        bot.send_message(chat_id, "✅ Question updated!")

    elif state == 'WAIT_FAQ_EDIT_A':
        fid = u['temp_data']['fid']
        if fid in db['faqs']:
            db['faqs'][fid]['a'] = text
            save_db()
        set_user_state(uid, 'IDLE')
        bot.send_message(chat_id, "✅ Answer updated!")

    # ── ADMIN CONFIG FSM ──────────────────
    elif state.startswith('WAIT_ADMIN_CFG_'):
        key = state.replace('WAIT_ADMIN_CFG_', '').lower()
        if 'config' not in db:
            db['config'] = {}
        db['config'][key] = text
        save_db()
        set_user_state(uid, 'IDLE')
        bot.send_message(chat_id, "✅ Setting updated successfully!")

    # ── ADMIN BROADCAST FSM ───────────────
    elif state == 'WAIT_ADMIN_BROADCAST':
        set_user_state(uid, 'IDLE')
        bot.send_message(chat_id, "⏳ Sending broadcast in background...")

        # Bug #6 fixed: non-blocking thread so bot stays responsive
        def do_broadcast(msg_text, admin_chat_id):
            sent, failed = 0, 0
            for user_id in list(db['users'].keys()):
                try:
                    bot.send_message(user_id, msg_text)
                    sent += 1
                except Exception:
                    failed += 1
            bot.send_message(admin_chat_id, f"✅ Broadcast complete!\n📤 Sent: {sent}\n❌ Failed: {failed}")

        threading.Thread(target=do_broadcast, args=(text, chat_id), daemon=True).start()

    # ── ADMIN USER MANAGEMENT FSM ─────────
    elif state == 'WAIT_ADMIN_USER_ID':
        if text not in db['users']:
            set_user_state(uid, 'IDLE')
            return bot.send_message(chat_id, "❌ User not found in DB.")

        target = db['users'][text]
        set_user_state(uid, 'IDLE')
        mk = types.InlineKeyboardMarkup()
        mk.row(
            types.InlineKeyboardButton("➕ Add Balance", callback_data=f"adminuser_add_{text}"),
            types.InlineKeyboardButton("➖ Deduct Balance", callback_data=f"adminuser_sub_{text}")
        )
        mk.add(types.InlineKeyboardButton("◀️ Back", callback_data="menu_admin"))
        info = (
            f"👤 *User Profile*\n"
            f"🆔 ID: `{text}`\n"
            f"💰 Balance: *${target.get('balance', 0)}*\n"
            f"📦 Purchases: *{target.get('purchases', 0)}*\n"
            f"🔗 Invites: *{target.get('invites', 0)}*\n"
            f"🗣 Language: *{target.get('lang', 'en')}*\n"
            f"📊 State: *{target.get('state', 'IDLE')}*"
        )
        bot.send_message(chat_id, info, reply_markup=mk, parse_mode='Markdown')

    elif state == 'WAIT_ADMIN_USER_ADD_BAL':
        if not text.replace('.', '', 1).isdigit():
            return bot.send_message(chat_id, "❌ Numbers only.")
        target_uid = u['temp_data']['target']
        if target_uid in db['users']:
            db['users'][target_uid]['balance'] = round(db['users'][target_uid]['balance'] + float(text), 2)
            save_db()
            bot.send_message(chat_id, f"✅ Added ${text} to user `{target_uid}`.\nNew balance: *${db['users'][target_uid]['balance']}*", parse_mode='Markdown')
        set_user_state(uid, 'IDLE')

    elif state == 'WAIT_ADMIN_USER_SUB_BAL':
        if not text.replace('.', '', 1).isdigit():
            return bot.send_message(chat_id, "❌ Numbers only.")
        target_uid = u['temp_data']['target']
        if target_uid in db['users']:
            # Bug #10 fixed: balance cannot go below 0
            new_bal = max(0.0, round(db['users'][target_uid]['balance'] - float(text), 2))
            db['users'][target_uid]['balance'] = new_bal
            save_db()
            bot.send_message(chat_id, f"✅ Deducted ${text} from user `{target_uid}`.\nNew balance: *${new_bal}*", parse_mode='Markdown')
        set_user_state(uid, 'IDLE')

# ─────────────────────────────────────────
# Callback router
# ─────────────────────────────────────────
@bot.callback_query_handler(func=lambda call: True)
def on_callback(call):
    # Bug #4 fixed: specific prefix list, not broad 'del' or 'edit'
    if str(call.from_user.id) == str(config.ADMIN_ID) and is_admin_callback(call.data):
        handle_admin_callback(call)
    else:
        handle_callback_user(call)

# ─────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────
if __name__ == '__main__':
    if not config.BOT_TOKEN:
        logger.error("BOT_TOKEN is missing!")
        sys.exit(1)

    load_db()

    version = "Unknown"
    try:
        with open(os.path.join(os.path.dirname(os.path.dirname(__file__)), 'VERSION'), 'r') as f:
            version = f.read().strip()
    except Exception:
        pass

    logger.info(f"BlueFalcon Bot V{version} Started! Admin: {config.ADMIN_ID}")
    bot.infinity_polling(timeout=30, long_polling_timeout=20, logger_level=None)
