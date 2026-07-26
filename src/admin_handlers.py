import uuid
from telebot import types
import config
from database import db, get_user, set_user_state, save_db
from locales import t
from bot_handlers import bot, send_inline_main_menu, get_lang

def handle_admin_callback(call):
    uid = call.from_user.id
    chat_id = call.message.chat.id
    l = get_lang(uid)
    data = call.data
    
    # Always acknowledge the callback
    try:
        bot.answer_callback_query(call.id)
    except Exception:
        pass
    
    if data == 'menu_admin':
        mk = types.InlineKeyboardMarkup()
        mk.row(types.InlineKeyboardButton(t(l, 'admin_btn_stats'), callback_data='admin_stats'))
        mk.row(
            types.InlineKeyboardButton(t(l, 'admin_btn_users'), callback_data='admin_users'),
            types.InlineKeyboardButton(t(l, 'admin_btn_broadcast'), callback_data='admin_broadcast')
        )
        mk.row(types.InlineKeyboardButton(t(l, 'admin_btn_settings'), callback_data='admin_settings'))
        mk.row(
            types.InlineKeyboardButton(t(l, 'admin_btn_products'), callback_data='admin_products'),
            types.InlineKeyboardButton(t(l, 'admin_btn_faqs'), callback_data='admin_faqs')
        )
        mk.row(types.InlineKeyboardButton(t(l, 'btn_back'), callback_data='menu_main'))
        bot.edit_message_text(t(l, 'admin_panel_title'), chat_id, call.message.message_id, reply_markup=mk, parse_mode='Markdown')

    elif data == 'admin_stats':
        mk = types.InlineKeyboardMarkup()
        mk.add(types.InlineKeyboardButton(t(l, 'btn_back'), callback_data='menu_admin'))
        users_count = len(db['users'])
        total_bal = sum(u.get('balance', 0) for u in db['users'].values())
        prods = len(db['products'])
        faqs = len(db['faqs'])
        text = t(l, 'admin_stats_title', users=users_count, total_bal=f"${total_bal:.2f}", prods=prods, faqs=faqs)
        bot.edit_message_text(text, chat_id, call.message.message_id, reply_markup=mk, parse_mode='Markdown')

    elif data == 'admin_users':
        set_user_state(uid, 'WAIT_ADMIN_USER_ID')
        bot.edit_message_text(t(l, 'admin_enter_user_id'), chat_id, call.message.message_id)

    elif data == 'admin_broadcast':
        set_user_state(uid, 'WAIT_ADMIN_BROADCAST')
        bot.edit_message_text(t(l, 'admin_enter_broadcast'), chat_id, call.message.message_id)

    elif data == 'admin_settings':
        mk = types.InlineKeyboardMarkup()
        mk.row(
            types.InlineKeyboardButton(t(l, 'admin_btn_welcome_en'), callback_data='admin_cfg_welcome_en'),
            types.InlineKeyboardButton(t(l, 'admin_btn_welcome_fa'), callback_data='admin_cfg_welcome_fa')
        )
        mk.row(
            types.InlineKeyboardButton(t(l, 'admin_btn_card_num'), callback_data='admin_cfg_card_num'),
            types.InlineKeyboardButton(t(l, 'admin_btn_card_name'), callback_data='admin_cfg_card_name')
        )
        mk.row(
            types.InlineKeyboardButton(t(l, 'admin_btn_support_id'), callback_data='admin_cfg_support_id'),
            types.InlineKeyboardButton(t(l, 'admin_btn_invite_bonus'), callback_data='admin_cfg_invite_bonus')
        )
        mk.row(types.InlineKeyboardButton(t(l, 'btn_back'), callback_data='menu_admin'))
        bot.edit_message_text(t(l, 'admin_settings_title'), chat_id, call.message.message_id, reply_markup=mk, parse_mode='Markdown')

    elif data.startswith('admin_cfg_'):
        key = data.replace('admin_cfg_', '', 1)
        set_user_state(uid, f'WAIT_ADMIN_CFG_{key.upper()}')
        bot.edit_message_text(t(l, 'admin_send_new_text', key=key), chat_id, call.message.message_id, parse_mode='Markdown')

    # Products Management
    elif data == 'admin_products':
        mk = types.InlineKeyboardMarkup()
        mk.add(types.InlineKeyboardButton(t(l, 'admin_btn_add_product'), callback_data='admin_add_prod'))
        for pid, p in db['products'].items():
            mk.add(types.InlineKeyboardButton(f"🛍️ {p['name']} (${p['price']})", callback_data=f'admin_prod_{pid}'))
        mk.add(types.InlineKeyboardButton(t(l, 'btn_back'), callback_data='menu_admin'))
        bot.edit_message_text(t(l, 'admin_products_title'), chat_id, call.message.message_id, reply_markup=mk, parse_mode='Markdown')

    elif data == 'admin_add_prod':
        set_user_state(uid, 'WAIT_PROD_NAME', {'msg_id': call.message.message_id})
        bot.edit_message_text(t(l, 'admin_send_new_text', key='Product Name'), chat_id, call.message.message_id, parse_mode='Markdown')

    elif data.startswith('admin_prod_'):
        pid = data.replace('admin_prod_', '', 1)
        if pid not in db['products']: return bot.answer_callback_query(call.id, t(l, 'admin_not_found'), show_alert=True)
        p = db['products'][pid]
        mk = types.InlineKeyboardMarkup()
        mk.row(
            types.InlineKeyboardButton(t(l, 'admin_btn_edit_name'), callback_data=f'editname_prod_{pid}'),
            types.InlineKeyboardButton(t(l, 'admin_btn_edit_price'), callback_data=f'editprice_prod_{pid}')
        )
        mk.row(
            types.InlineKeyboardButton(t(l, 'admin_btn_edit_desc'), callback_data=f'editdesc_prod_{pid}'),
            types.InlineKeyboardButton(t(l, 'admin_btn_edit_content'), callback_data=f'editcontent_prod_{pid}')
        )
        mk.row(types.InlineKeyboardButton(t(l, 'admin_btn_remove'), callback_data=f'delprod_{pid}'))
        mk.row(types.InlineKeyboardButton(t(l, 'btn_back'), callback_data='admin_products'))
        
        info = t(l, 'admin_product_info', name=p['name'], price=f"${p['price']}", desc=p.get('description', '—'), content=p.get('content', '—'))
        bot.edit_message_text(info, chat_id, call.message.message_id, reply_markup=mk, parse_mode='Markdown')

    elif data.startswith('editname_prod_'):
        pid = data.replace('editname_prod_', '', 1)
        if pid not in db['products']:
            return bot.answer_callback_query(call.id, t(l, 'admin_not_found'), show_alert=True)
        set_user_state(uid, 'WAIT_PROD_EDIT_NAME', {'pid': pid})
        bot.edit_message_text(t(l, 'admin_send_new_text', key='Product Name'), chat_id, call.message.message_id, parse_mode='Markdown')

    elif data.startswith('editprice_prod_'):
        pid = data.replace('editprice_prod_', '', 1)
        if pid not in db['products']:
            return bot.answer_callback_query(call.id, t(l, 'admin_not_found'), show_alert=True)
        set_user_state(uid, 'WAIT_PROD_EDIT_PRICE', {'pid': pid})
        bot.edit_message_text(t(l, 'admin_fsm_prod_price'), chat_id, call.message.message_id)
        
    elif data.startswith('editdesc_prod_'):
        pid = data.replace('editdesc_prod_', '', 1)
        if pid not in db['products']:
            return bot.answer_callback_query(call.id, t(l, 'admin_not_found'), show_alert=True)
        set_user_state(uid, 'WAIT_PROD_EDIT_DESC', {'pid': pid})
        bot.edit_message_text(t(l, 'admin_fsm_prod_desc'), chat_id, call.message.message_id)
        
    elif data.startswith('editcontent_prod_'):
        pid = data.replace('editcontent_prod_', '', 1)
        if pid not in db['products']:
            return bot.answer_callback_query(call.id, t(l, 'admin_not_found'), show_alert=True)
        set_user_state(uid, 'WAIT_PROD_EDIT_CONTENT', {'pid': pid})
        bot.edit_message_text(t(l, 'admin_fsm_prod_content'), chat_id, call.message.message_id)

    elif data.startswith('delprod_'):
        pid = data.replace('delprod_', '', 1)
        if pid in db['products']:
            del db['products'][pid]
            save_db()
            bot.answer_callback_query(call.id, "🗑", show_alert=False)
            call.data = 'admin_products'
            handle_admin_callback(call)
        else:
            bot.answer_callback_query(call.id, t(l, 'admin_not_found'), show_alert=True)

    # FAQs Management
    elif data == 'admin_faqs':
        mk = types.InlineKeyboardMarkup()
        mk.add(types.InlineKeyboardButton(t(l, 'admin_btn_add_faq'), callback_data='admin_add_faq'))
        for fid, f in db['faqs'].items():
            q = f['q']
            label = q if len(q) <= 20 else q[:20] + '...'
            mk.add(types.InlineKeyboardButton(f"❓ {label}", callback_data=f'admin_faq_{fid}'))
        mk.add(types.InlineKeyboardButton(t(l, 'btn_back'), callback_data='menu_admin'))
        bot.edit_message_text(t(l, 'admin_faqs_title'), chat_id, call.message.message_id, reply_markup=mk, parse_mode='Markdown')

    elif data == 'admin_add_faq':
        set_user_state(uid, 'WAIT_FAQ_Q')
        bot.edit_message_text(t(l, 'admin_send_new_text', key='FAQ Question'), chat_id, call.message.message_id, parse_mode='Markdown')

    elif data.startswith('admin_faq_'):
        fid = data.replace('admin_faq_', '', 1)
        if fid not in db['faqs']: return bot.answer_callback_query(call.id, t(l, 'admin_not_found'), show_alert=True)
        f = db['faqs'][fid]
        mk = types.InlineKeyboardMarkup()
        mk.row(
            types.InlineKeyboardButton(t(l, 'admin_btn_edit_q'), callback_data=f'editq_faq_{fid}'),
            types.InlineKeyboardButton(t(l, 'admin_btn_edit_a'), callback_data=f'edita_faq_{fid}')
        )
        mk.row(types.InlineKeyboardButton(t(l, 'admin_btn_remove'), callback_data=f'delfaq_{fid}'))
        mk.row(types.InlineKeyboardButton(t(l, 'btn_back'), callback_data='admin_faqs'))
        bot.edit_message_text(t(l, 'admin_faq_info', q=f['q'], a=f['a']), chat_id, call.message.message_id, reply_markup=mk, parse_mode='Markdown')

    elif data.startswith('editq_faq_'):
        fid = data.replace('editq_faq_', '', 1)
        set_user_state(uid, 'WAIT_FAQ_EDIT_Q', {'fid': fid})
        bot.edit_message_text(t(l, 'admin_send_new_text', key='Question'), chat_id, call.message.message_id, parse_mode='Markdown')

    elif data.startswith('edita_faq_'):
        fid = data.replace('edita_faq_', '', 1)
        set_user_state(uid, 'WAIT_FAQ_EDIT_A', {'fid': fid})
        bot.edit_message_text(t(l, 'admin_send_new_text', key='Answer'), chat_id, call.message.message_id, parse_mode='Markdown')

    elif data.startswith('delfaq_'):
        fid = data.replace('delfaq_', '', 1)
        if fid in db['faqs']:
            del db['faqs'][fid]
            save_db()
            bot.answer_callback_query(call.id, "🗑", show_alert=False)
            call.data = 'admin_faqs'
            handle_admin_callback(call)
        else:
            bot.answer_callback_query(call.id, t(l, 'admin_not_found'), show_alert=True)

    # User Management Balance Callbacks
    elif data.startswith('adminuser_add_'):
        target = data.replace('adminuser_add_', '', 1)
        set_user_state(uid, 'WAIT_ADMIN_USER_ADD_BAL', {'target': target})
        bot.edit_message_text(t(l, 'admin_enter_add_bal', target=target), chat_id, call.message.message_id)

    elif data.startswith('adminuser_sub_'):
        target = data.replace('adminuser_sub_', '', 1)
        set_user_state(uid, 'WAIT_ADMIN_USER_SUB_BAL', {'target': target})
        bot.edit_message_text(t(l, 'admin_enter_sub_bal', target=target), chat_id, call.message.message_id)

    # Approving/Rejecting receipts
    elif data.startswith('approve_') or data.startswith('reject_'):
        parts = data.split('_')
        action = parts[0]
        user_id = parts[1]
        amount = parts[2] if len(parts) > 2 else 0
        
        target_lang = get_lang(user_id)
        
        if action == 'approve':
            u = get_user(user_id)
            u['balance'] = round(u['balance'] + float(amount), 2)
            save_db()
            bot.edit_message_text(t(l, 'admin_receipt_approved', amount=f"${amount}", user=user_id), chat_id, call.message.message_id)
            try:
                bot.send_message(user_id, t(target_lang, 'receipt_approved', amount=amount, new_balance=u['balance']), parse_mode='Markdown')
            except Exception:
                pass
        else:
            bot.edit_message_text(t(l, 'admin_receipt_rejected', user=user_id), chat_id, call.message.message_id)
            try:
                bot.send_message(user_id, t(target_lang, 'receipt_rejected'))
            except Exception:
                pass
