import telebot
from telebot import types
import config
from database import db, get_user, set_user_state, save_db
from locales import t
from datetime import datetime

bot = telebot.TeleBot(config.BOT_TOKEN, parse_mode='Markdown')

# Cache bot username once at startup to avoid an API call on every invite tap (Bug #13 fix)
try:
    BOT_USERNAME = bot.get_me().username
except Exception:
    BOT_USERNAME = None

def get_lang(uid):
    return get_user(uid).get('lang') or 'en'

def send_language_selection(chat_id):
    mk = types.InlineKeyboardMarkup()
    mk.row(
        types.InlineKeyboardButton("🇬🇧 English", callback_data='setlang_en'),
        types.InlineKeyboardButton("🇮🇷 فارسی", callback_data='setlang_fa')
    )
    bot.send_message(chat_id, "🌍 Please select your language / لطفا زبان خود را انتخاب کنید:", reply_markup=mk)

def send_welcome(chat_id, uid):
    u = get_user(uid)
    l = u.get('lang') or 'en'
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(
        types.KeyboardButton(t(l, 'btn_main_menu')),
        types.KeyboardButton(t(l, 'btn_restart'))
    )
    bot.send_message(chat_id, t(l, 'system_ready'), reply_markup=markup)
    send_inline_main_menu(chat_id, uid)

def send_inline_main_menu(chat_id, uid):
    l = get_lang(uid)
    mk = types.InlineKeyboardMarkup()
    mk.row(
        types.InlineKeyboardButton(t(l, 'btn_products'), callback_data='menu_products'),
        types.InlineKeyboardButton(t(l, 'btn_account'), callback_data='menu_account')
    )
    mk.row(
        types.InlineKeyboardButton(t(l, 'btn_faq'), callback_data='menu_faq'),
        types.InlineKeyboardButton(t(l, 'btn_support'), callback_data='menu_support')
    )
    if str(uid) == str(config.ADMIN_ID):
        mk.add(types.InlineKeyboardButton(t(l, 'btn_admin'), callback_data='menu_admin'))

    bot.send_message(chat_id, t(l, 'welcome'), reply_markup=mk)

def handle_callback_user(call):
    uid = call.from_user.id
    chat_id = call.message.chat.id
    l = get_lang(uid)
    data = call.data

    # Always acknowledge the callback to remove the "loading" spinner
    try:
        bot.answer_callback_query(call.id)
    except Exception:
        pass

    if data.startswith('setlang_'):
        u = get_user(uid)
        u['lang'] = data.split('_')[1]
        save_db()
        bot.delete_message(chat_id, call.message.message_id)
        bot.answer_callback_query(call.id, t(u['lang'], 'lang_selected'))
        send_welcome(chat_id, uid)

    elif data == 'menu_main':
        bot.delete_message(chat_id, call.message.message_id)
        send_inline_main_menu(chat_id, uid)

    elif data == 'menu_products':
        if not db['products']:
            mk = types.InlineKeyboardMarkup()
            mk.add(types.InlineKeyboardButton(t(l, 'btn_back'), callback_data='menu_main'))
            bot.edit_message_text(t(l, 'no_products'), chat_id, call.message.message_id, reply_markup=mk)
            return
        mk = types.InlineKeyboardMarkup(row_width=1)
        for pid, p in db['products'].items():
            mk.add(types.InlineKeyboardButton(f"{p['name']} — ${p['price']}", callback_data=f'viewprod_{pid}'))
        mk.add(types.InlineKeyboardButton(t(l, 'btn_back'), callback_data='menu_main'))
        bot.edit_message_text(t(l, 'products'), chat_id, call.message.message_id, reply_markup=mk)

    elif data.startswith('viewprod_'):
        pid = data.replace('viewprod_', '', 1)
        p = db['products'].get(pid)
        if not p:
            bot.answer_callback_query(call.id, "❌ Product not found!", show_alert=True)
            return
        mk = types.InlineKeyboardMarkup()
        mk.add(types.InlineKeyboardButton(t(l, 'btn_buy'), callback_data=f'buyprod_{pid}'))
        mk.add(types.InlineKeyboardButton(t(l, 'btn_back'), callback_data='menu_products'))
        desc = p.get('description', '—')
        bot.edit_message_text(
            t(l, 'buy_product', name=p['name'], description=desc, price=p['price']),
            chat_id, call.message.message_id, reply_markup=mk
        )

    elif data.startswith('buyprod_'):
        pid = data.replace('buyprod_', '', 1)
        p = db['products'].get(pid)
        u = get_user(uid)
        if not p:
            bot.answer_callback_query(call.id, "❌ Product not found!", show_alert=True)
            return
        if u['balance'] >= p['price']:
            u['balance'] = round(u['balance'] - p['price'], 2)
            u['purchases'] += 1

            # Record order in history
            from uuid import uuid4
            oid = str(uuid4())[:8]
            db['orders'][oid] = {
                'uid': str(uid),
                'product_id': pid,
                'name': p['name'],
                'price': p['price'],
                'date': datetime.now().strftime('%Y-%m-%d %H:%M')
            }

            # Reward inviter if applicable
            if u.get('invited_by'):
                try:
                    bonus = float(db['config'].get('invite_bonus', '0'))
                except (ValueError, TypeError):
                    bonus = 0.0
                if bonus > 0:
                    inviter = get_user(u['invited_by'])
                    inviter['balance'] = round(inviter['balance'] + bonus, 2)
                    inviter['active_invites'] += 1
                    save_db()
                    try:
                        bot.send_message(u['invited_by'], t(get_lang(u['invited_by']), 'inviter_rewarded', bonus=bonus))
                    except Exception:
                        pass
                else:
                    inviter = get_user(u['invited_by'])
                    inviter['active_invites'] += 1

            save_db()
            bot.answer_callback_query(call.id, "✅ Purchase successful!", show_alert=True)
            bot.delete_message(chat_id, call.message.message_id)
            # Deliver product content
            content = p.get('content', '—')
            bot.send_message(chat_id, t(l, 'purchase_success', content=content))
        else:
            bot.answer_callback_query(
                call.id,
                t(l, 'insufficient_funds', balance=u['balance']),
                show_alert=True
            )

    elif data == 'menu_account':
        u = get_user(uid)
        mk = types.InlineKeyboardMarkup()
        mk.row(
            types.InlineKeyboardButton(t(l, 'btn_add_funds'), callback_data='menu_add_funds'),
            types.InlineKeyboardButton(t(l, 'btn_invite'), callback_data='menu_invite')
        )
        mk.row(
            types.InlineKeyboardButton(t(l, 'btn_orders'), callback_data='menu_orders'),
            types.InlineKeyboardButton(t(l, 'btn_change_lang'), callback_data='menu_change_lang')
        )
        mk.add(types.InlineKeyboardButton(t(l, 'btn_back'), callback_data='menu_main'))
        text = t(l, 'my_account',
                 balance=u['balance'],
                 purchases=u['purchases'],
                 invites=u['invites'],
                 active_invites=u['active_invites'])
        bot.edit_message_text(text, chat_id, call.message.message_id, reply_markup=mk)

    elif data == 'menu_orders':
        user_orders = [o for o in db.get('orders', {}).values() if o.get('uid') == str(uid)]
        if not user_orders:
            mk = types.InlineKeyboardMarkup()
            mk.add(types.InlineKeyboardButton(t(l, 'btn_back'), callback_data='menu_account'))
            bot.edit_message_text(t(l, 'no_orders'), chat_id, call.message.message_id, reply_markup=mk)
            return
        # Show last 10 orders, newest first
        user_orders = sorted(user_orders, key=lambda o: o.get('date', ''), reverse=True)[:10]
        history_text = t(l, 'order_history_title')
        for o in user_orders:
            history_text += t(l, 'order_entry', name=o['name'], price=o['price'], date=o['date'])
        mk = types.InlineKeyboardMarkup()
        mk.add(types.InlineKeyboardButton(t(l, 'btn_back'), callback_data='menu_account'))
        bot.edit_message_text(history_text, chat_id, call.message.message_id, reply_markup=mk)

    elif data == 'menu_change_lang':
        bot.delete_message(chat_id, call.message.message_id)
        send_language_selection(chat_id)

    elif data == 'menu_add_funds':
        mk = types.InlineKeyboardMarkup()
        mk.add(types.InlineKeyboardButton(t(l, 'btn_card'), callback_data='fund_card'))
        mk.add(types.InlineKeyboardButton(t(l, 'btn_back'), callback_data='menu_account'))
        bot.edit_message_text(t(l, 'add_funds'), chat_id, call.message.message_id, reply_markup=mk)

    elif data == 'fund_card':
        mk = types.InlineKeyboardMarkup()
        mk.add(types.InlineKeyboardButton(t(l, 'btn_submit_receipt'), callback_data='submit_amount'))
        mk.add(types.InlineKeyboardButton(t(l, 'btn_back'), callback_data='menu_add_funds'))
        # Bug #2 fixed: do NOT pass card_num kwarg — t() builds the full string from config
        bot.edit_message_text(t(l, 'card_transfer'), chat_id, call.message.message_id, reply_markup=mk)

    elif data == 'submit_amount':
        # Bug #3 fixed: first ask how much was transferred
        set_user_state(uid, 'WAIT_RECEIPT_AMOUNT', {'msg_id': call.message.message_id})
        bot.edit_message_text(t(l, 'enter_amount'), chat_id, call.message.message_id)

    elif data == 'submit_receipt':
        set_user_state(uid, 'WAIT_RECEIPT', {'msg_id': call.message.message_id})
        bot.edit_message_text(t(l, 'enter_receipt'), chat_id, call.message.message_id)

    elif data == 'menu_invite':
        u = get_user(uid)
        username = BOT_USERNAME or bot.get_me().username
        link = f"https://t.me/{username}?start={uid}"
        mk = types.InlineKeyboardMarkup()
        mk.add(types.InlineKeyboardButton(t(l, 'btn_back'), callback_data='menu_account'))
        text = t(l, 'invite_friend', link=link, total=u['invites'], active=u['active_invites'])
        bot.edit_message_text(text, chat_id, call.message.message_id, reply_markup=mk)

    elif data == 'menu_faq':
        if not db['faqs']:
            mk = types.InlineKeyboardMarkup()
            mk.add(types.InlineKeyboardButton(t(l, 'btn_back'), callback_data='menu_main'))
            bot.edit_message_text(t(l, 'no_faqs'), chat_id, call.message.message_id, reply_markup=mk)
            return
        mk = types.InlineKeyboardMarkup(row_width=1)
        for fid, f in db['faqs'].items():
            mk.add(types.InlineKeyboardButton(f['q'], callback_data=f'viewfaq_{fid}'))
        mk.add(types.InlineKeyboardButton(t(l, 'btn_back'), callback_data='menu_main'))
        bot.edit_message_text(t(l, 'faq_list'), chat_id, call.message.message_id, reply_markup=mk)

    elif data.startswith('viewfaq_'):
        fid = data.replace('viewfaq_', '', 1)
        f = db['faqs'].get(fid)
        if not f:
            bot.answer_callback_query(call.id, "❌ Not found!", show_alert=True)
            return
        mk = types.InlineKeyboardMarkup()
        mk.add(types.InlineKeyboardButton(t(l, 'btn_back'), callback_data='menu_faq'))
        bot.edit_message_text(f"❓ *{f['q']}*\n\n💡 {f['a']}", chat_id, call.message.message_id, reply_markup=mk)

    elif data == 'menu_support':
        mk = types.InlineKeyboardMarkup()
        mk.add(types.InlineKeyboardButton(t(l, 'btn_back'), callback_data='menu_main'))
        bot.edit_message_text(t(l, 'contact_support'), chat_id, call.message.message_id, reply_markup=mk)
