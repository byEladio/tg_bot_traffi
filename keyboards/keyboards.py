from aiogram.types import ReplyKeyboardMarkup,InlineKeyboardMarkup, KeyboardButton,InlineKeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from config import admins
from database.requests import users, groups, tasks, settings


async def main_kb_reply(chat_id):
    user = await users.get_user(chat_id)
    builder = ReplyKeyboardBuilder()
    if int(chat_id) in admins:
        builder.add(KeyboardButton(text="🧠 Админка"))

    builder.add(KeyboardButton(text="🎯 Завдання"))
    builder.add(KeyboardButton(text=f"💰 {user.balance}$"))
    builder.add(KeyboardButton(text="👥 Допомога"))
    builder.add(KeyboardButton(text="💳 Вивід коштів"))
    builder.add(KeyboardButton(text="Запросити друга"))
    if chat_id in admins:
        builder.adjust(1,1,2)
    else:
        builder.adjust(1, 1, 2)
    return builder.adjust( 1, 2).as_markup(resize_keyboard=True)

async def main_kb_inline():
    builder = InlineKeyboardBuilder()
    understand_button = await settings.get("understand_button")
    builder.add(InlineKeyboardButton(text=understand_button, callback_data="understand"))
    return builder.as_markup()

async def main_admin_kb_inline():
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="➕ Додати завдання", callback_data="add_task"))
    builder.add(InlineKeyboardButton(text="✏️ Редагувати завдання", callback_data="edit_task"))
    builder.add(InlineKeyboardButton(text="👥 Керування групами", callback_data="groupmain"))
    builder.add(InlineKeyboardButton(text="⚙️ Налаштування", callback_data="settings_main"))
    builder.add(InlineKeyboardButton(text="📢 Розсилка", callback_data="all_users"))
    builder.add(InlineKeyboardButton(text="⚙️ Изменить баланс", callback_data="edit_balance_user"))
    return builder.adjust(2).as_markup()

async def main_group_kb_inline():
    grouplist = await groups.get_all()
    builder = InlineKeyboardBuilder()
    for group in grouplist:
        builder.add(InlineKeyboardButton(text=f"Группа {group.title}", callback_data=f"groupinfo_{group.group_id}"))
    builder.adjust(2)

    builder.row(InlineKeyboardButton(text="➕Создать новую группу", callback_data="add_group"),width=1)
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="back_admin_list"),width=1)
    return builder.as_markup()

async def group_info_kb_inline(id):
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="Изменить имя группы", callback_data=f"groupInfoEditTitle_{id}"))
    builder.add(InlineKeyboardButton(text="Изменить ID чата", callback_data=f"groupInfoEditUrl_{id}"))
    builder.add(InlineKeyboardButton(text="🗑️ Видалити", callback_data=f"groupInfoDelete_{id}"))
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="back_admin_list"), width=1)
    return builder.adjust(1).as_markup()

async def back_group_info_kb_inline(id):
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"groupinfo_{id}"), width=1)
    return builder.as_markup()




async def get_task_type_keyboard():
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="📢 Підписка", callback_data="type_subscription"))
    # builder.add(InlineKeyboardButton(text="🔒 Приватна підписка", callback_data="type_private_subscription"))
    builder.add(InlineKeyboardButton(text="📝 Реєстрація", callback_data="type_registration"))
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="back_admin_list"), width=1)
    return builder.adjust(1).as_markup()


async def group_list(edit_list=None):
    group_list = await groups.get_all()
    builder = InlineKeyboardBuilder()
    for group in group_list:
        if edit_list is None:
            builder.add(InlineKeyboardButton(text=f"Группа {group.title}", callback_data=f"group_{group.id}"))
        else:
            builder.add(InlineKeyboardButton(text=f"Группа {group.title}", callback_data=f"grouplist_{group.id}"))
    builder.adjust(2)
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="back_admin_list"), width=1)
    return builder.as_markup()

async def task_list_group(id, active):
    if active:
        tasks_list = await tasks.get_all_group_active(int(id))
    else:
        tasks_list = await tasks.get_all_group_unactive(int(id))

    builder = InlineKeyboardBuilder()
    for task in tasks_list:
        builder.add(InlineKeyboardButton(text=f"{task.title} | {task.reward}$",callback_data=f"task_list_{task.id}"))
        if active:
            builder.add(InlineKeyboardButton(text="⬆️", callback_data=f"swap_top_{task.group_id}_{task.id}"))
            builder.add(InlineKeyboardButton(text="⬇️️", callback_data=f"swap_bottom_{task.group_id}_{task.id}"))
    if active:
        builder.add(InlineKeyboardButton(text="Показать неактивные задачи", callback_data=f"swow_unactive_{id}"))
        builder.adjust(3)
    else:
        builder.add(InlineKeyboardButton(text="Показать активные задачи", callback_data=f"show_active_tasks_{id}"))
        builder.adjust(1)
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="back_admin_list"), width=1)
    return builder.as_markup()


async def task_edit_kb(id):
    builder = InlineKeyboardBuilder()
    task = await tasks.get_task(id)
    builder.add(InlineKeyboardButton(text="✏️ Змінити назву", callback_data=f"task_edit_name_{id}"))
    builder.add(InlineKeyboardButton(text="📝 Змінити опис", callback_data=f"task_edit_description_{id}"))
    builder.add(InlineKeyboardButton(text="💰 Змінити винагороду", callback_data=f"task_edit_reward_{id}"))
    builder.add(InlineKeyboardButton(text="🔗 Змінити URL", callback_data=f"task_edit_url_{id}"))
    if task.channel_url:
        builder.add(InlineKeyboardButton(text="Сменить ID", callback_data=f"task_edit_channel_id_{id}"))
    if task.registration_id is not None:
        color = "🟢" if int(task.registration_id) else "🔴"
        builder.add(InlineKeyboardButton(text=f"{color} ID", callback_data=f"swap_auto_id_{id}"))

    builder.add(InlineKeyboardButton(text="🗑️ Видалити", callback_data=f"task_edit_delete_{id}"))
    if task.active:
        builder.add(InlineKeyboardButton(text="❌ Скасувати", callback_data=f"task_edit_show_inactive_tasks_{id}"))
    else:
        builder.add(InlineKeyboardButton(text="✅ Активувати", callback_data=f"task_edit_confirm_activate_{id}"))
    builder.add(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"show_active_tasks_{task.group_id}"))
    return builder.adjust(1).as_markup()

async def task_back(id):
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"back_task_{id}"))
    return builder.adjust(1).as_markup()


async def back_admin_list_inline():
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="back_admin_list"), width=1)
    return builder.as_markup()

async def setting_main_inline():
    builder = InlineKeyboardBuilder()

    seting_min_withdrawal = await settings.get("min_withdrawal")
    setting_auto_approve = int(await settings.get("auto_approve"))
    timer_auto_approve = await settings.get("approve_timer")
    builder.add(InlineKeyboardButton(text=f"💰 Змінити мін. суму ({seting_min_withdrawal}$)",
                                     callback_data="settings_edit_editmin_withdrawal"))
    builder.add(InlineKeyboardButton(text="Текст support", callback_data="settings_edit_support_text"))
    if setting_auto_approve:
        builder.add(InlineKeyboardButton(text="🟢 Авто подтверждение", callback_data="swap_auto_approve"))
    else:
        builder.add(InlineKeyboardButton(text="🔴 Авто подтверждение", callback_data="swap_auto_approve"))
    builder.add(InlineKeyboardButton(text="Кнопка в основном тексте", callback_data="settings_edit_setting_understand_button"))
    builder.add(InlineKeyboardButton(text="Текст после кнопки", callback_data="settings_edit_setting_after_understand"))
    builder.add(InlineKeyboardButton(text="Текст основной", callback_data="settings_edit_setting_welcome"))
    builder.add(InlineKeyboardButton(text=f"Кол-во секунд approve ({timer_auto_approve} сек)", callback_data="settings_edit_setting_approve_timer"))


    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="back_admin_list"), width=1)

    return builder.adjust(1).as_markup()


async def cancel_all():
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="❌ Cкасувати", callback_data="cancel_all"))
    return builder.as_markup()

async def withdrawal_admin(id):
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="✅ Підтвердити", callback_data=f"withdrawalAccept_{id}"))
    builder.add(InlineKeyboardButton(text="❌ Відхилити", callback_data=f"withdrawalCancel_{id}"))
    return builder.adjust(2).as_markup()


async def get_task_inline(id,types,url):
    builder = InlineKeyboardBuilder()
    if types == "subscription":
        builder.add(InlineKeyboardButton(text="👉 Перейти в канал", url=url))
        builder.add(InlineKeyboardButton(text="✅ Перевірити підписку", callback_data=f"check_complete_task_{id}"))
    elif types == "registration":
        builder.add(InlineKeyboardButton(text="🌐 Перейти на сайт", url=url))
        builder.button(
            text="📸 Надіслати скріншот",
            callback_data=f"check_complete_registration_task_{id}"
        )
    return builder.adjust(1).as_markup()

async def complete_task(id, chat_id, timer=None):
    builder = InlineKeyboardBuilder()
    auto_approve = int(await settings.get("auto_approve"))
    builder.button(text="✅ Підтвердити",callback_data=f"complete_task_1_{chat_id}_{id}")
    builder.button(text="❌ Відхилити",callback_data=f"complete_task_0_{chat_id}_{id}")
    if auto_approve:
        builder.button(text=f"Авто подтверждение: {timer}", callback_data=f"test")
    return builder.adjust(1).as_markup()


async def task_get_id():
    builder = ReplyKeyboardBuilder()
    builder.button(text="✅ Да")
    builder.button(text="❌ Нет")
    return builder.adjust(2).as_markup()

async def auto_complete_task(text):
    builder = InlineKeyboardBuilder()
    builder.button(text=f"{text}",callback_data="test")
    return builder.adjust(1).as_markup()


async def all_users_sub_main():
    grouplist = await groups.get_all()
    builder = InlineKeyboardBuilder()
    for group in grouplist:
        builder.add(InlineKeyboardButton(text=f"Группа {group.title}", callback_data=f"sendmsg_{group.group_id}"))
    builder.adjust(2)
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="back_admin_list"), width=1)
    return builder.as_markup()

async def all_users_main():
    builder = InlineKeyboardBuilder()
    builder.button(text=f"По ID", callback_data="all_users_ids")
    builder.button(text=f"По балансу", callback_data="all_users_balance")
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="back_admin_list"), width=1)
    return builder.adjust(1).as_markup()