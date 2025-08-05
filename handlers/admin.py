import asyncio

from aiogram import Router, F, Bot, html
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, ReplyKeyboardRemove
from config import admins

from keyboards.keyboards import (main_admin_kb_inline, get_task_type_keyboard, group_list, task_list_group,
                                 task_edit_kb, task_back, main_group_kb_inline, group_info_kb_inline,
                                 back_group_info_kb_inline, setting_main_inline, back_admin_list_inline,
                                 task_get_id, main_kb_reply, all_users_main, cancel_all, all_users_sub_main)
from fsm.fsm import new_task_fsm, task_edit, group, setting, all_message, edit_user
from database.requests import tasks, groups, settings, users
from utils.utils_functions import task_info


adm = Router()


@adm.message(F.text == "🧠 Админка")
async def main_admin(message: Message):
    if not message.from_user.id in admins:
        return
    await message.answer("Добро пожаловать в админку",reply_markup=await main_admin_kb_inline())


@adm.callback_query(F.data == "add_task")
async def add_task(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.answer("📝 Виберіть тип завдання:" , reply_markup=await get_task_type_keyboard())

@adm.callback_query(F.data.startswith("type_"))
async def type_subscription(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(new_task_fsm.group_id)
    await state.update_data(task_type=callback.data.split("_")[1])
    await callback.message.answer("Выберите группу для задания", reply_markup=await group_list())


@adm.callback_query(F.data.startswith("group_"))
async def group_subscription(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.answer("📝 Введіть назву завдання:")
    await state.set_state(new_task_fsm.name)
    await state.update_data(group_id=callback.data.split("_")[1])

@adm.message(new_task_fsm.name)
async def task_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    data = await state.get_data()
    if data['task_type'] == "registration":
        await state.set_state(new_task_fsm.registration_id)
        await message.answer("Надо ли ID?",reply_markup=await task_get_id())
    else:
        await message.answer("📝 Введіть опис завдання:")
        await state.set_state(new_task_fsm.description)

@adm.message(new_task_fsm.registration_id)
async def task_registration_id(message: Message, state: FSMContext):
    if message.text == "✅ Да":
        await state.update_data(registration_id="1")
    else:
        await state.update_data(registration_id="0")
    await message.answer("📝 Введіть опис завдання:", reply_markup=ReplyKeyboardRemove())
    await state.set_state(new_task_fsm.description)

@adm.message(new_task_fsm.description)
async def task_description(message: Message, state: FSMContext):
    await state.update_data(description=message.text)
    await message.answer("💰 Введіть винагороду (в $):")
    await state.set_state(new_task_fsm.reward)

@adm.message(new_task_fsm.reward)
async def task_reward(message: Message, state: FSMContext):
    try:
        reward = float(message.text)
        await state.update_data(reward=reward)
        data = await state.get_data()
        if data['task_type'] == "subscription":
            await message.answer("Введите ид канала/чата\nИд можно получить в этом боте: @getmy_idbot")
            await state.set_state(new_task_fsm.channel_id)
        else:
            await message.answer("🔗 Введіть URL сайту")
            await state.set_state(new_task_fsm.url)
    except ValueError:
        await message.answer("❗ Будь ласка, введіть число (наприклад: 10 або 5.5)")

@adm.message(new_task_fsm.channel_id)
async def task_channel_id(message:Message, state:FSMContext):
    if message.text:
        await state.update_data(channel_id=message.text)
        await message.answer("🔗 Введіть URL каналу або його username:")
        await state.set_state(new_task_fsm.url)
    else:
        await message.answer("ид чата\канала должен быть цифры")


@adm.message(new_task_fsm.url)
async def task_url(message: Message, state: FSMContext):
    text = message.text
    if message.text.startswith("@"):
        text = message.text.replace("@","https://t.me/")
    data = await state.get_data()

    if data['task_type'] == "subscription":
        if text.startswith("https://t.me/"):
            newtask = await tasks.add_task(
                types=data['task_type'],
                title=data["name"],
                description=data["description"],
                reward=data["reward"],
                group_id=data['group_id'],
                # registration_id="0",
                channel_id=data['channel_id'],
                channel_url=text,
            )
            if newtask:
                await message.answer("✅ Завдання успішно створено!", reply_markup=await main_kb_reply(message.from_user.id))
                await state.clear()
        else:
            await message.answer("❌ Невірний формат URL. Має починатися з 'https://t.me/ або с @'\nСпробуйте ще раз:")

    if data['task_type'] == "registration":
        if message.text.startswith("https://"):
            newtask = await tasks.add_task(
                types=data['task_type'],
                title=data["name"],
                description=data["description"],
                reward=data["reward"],
                group_id=data['group_id'],
                registration_id=data['registration_id'],
                registration_url=text,
            )
            if newtask:
                await message.answer("✅ Завдання успішно створено!", reply_markup=await main_kb_reply(message.from_user.id))
                await state.clear()
        else:
            await message.answer("❌ Невірний формат URL. Має починатися з 'https://'\nСпробуйте ще раз:")


@adm.callback_query(F.data == "edit_task")
async def edit_task(callback:CallbackQuery, state: FSMContext):
    await callback.message.edit_text("Выбери группу для списка заданий", reply_markup=await group_list(edit_list=True))


@adm.callback_query(F.data.startswith("grouplist_"))
@adm.callback_query(F.data.startswith("show_active_tasks"))
async def task_list(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text("Список заданий для группы",
                                  reply_markup=await task_list_group(callback.data.split("_")[-1], True))


@adm.callback_query(F.data.startswith("swap_top_"))
async def swap_top(callback: CallbackQuery):
    swap = await tasks.swap_top(callback.data.split("_")[-1])
    if swap:
        await callback.message.edit_reply_markup(reply_markup=await task_list_group(callback.data.split("_")[-2], True))
    else:
        await callback.answer("Не смог поменять")

@adm.callback_query(F.data.startswith("swap_bottom_"))
async def swap_bottom(callback: CallbackQuery):
    swap = await tasks.swap_bottom(callback.data.split("_")[-1])
    if swap:
        await callback.message.edit_reply_markup(reply_markup=await task_list_group(callback.data.split("_")[-2], True))
    else:
        await callback.answer("Не смог поменять")

@adm.callback_query(F.data.startswith("task_list_"))
@adm.callback_query(F.data.startswith("back_task_"))
async def task_list(callback: CallbackQuery, state: FSMContext):
    task = await task_info(callback.data.split("_")[-1])
    await callback.message.edit_text(f"{task}",
                                     reply_markup=await task_edit_kb(callback.data.split("_")[-1]))
    await state.clear()


@adm.callback_query(F.data.startswith("task_edit_name_"))
async def task_edit_name(callback: CallbackQuery, state: FSMContext):
    await state.set_state(task_edit.name)
    await state.update_data(id=callback.data.split("_")[-1])
    await callback.message.edit_text("Введите новое имя задачи",
                                     reply_markup=await task_back(callback.data.split("_")[-1]))

@adm.message(task_edit.name)
async def task_edit_name(message: Message, state: FSMContext):
    data = await state.get_data()
    edit_name = await tasks.edit_name(data["id"], message.text)
    if edit_name:
        await message.answer("Название успешно измененно")
        task = await task_info(data["id"])
        await message.answer(f"{task}",
                             reply_markup=await task_edit_kb(data["id"]))

@adm.callback_query(F.data.startswith("task_edit_description_"))
async def task_edit_description(callback: CallbackQuery, state: FSMContext):
    await state.set_state(task_edit.description)
    await state.update_data(id=callback.data.split("_")[-1])
    await callback.message.edit_text("Введите новое описание задачи",
                                     reply_markup=await task_back(callback.data.split("_")[-1]))

@adm.message(task_edit.description)
async def task_edit_description(message: Message, state: FSMContext):
    data = await state.get_data()
    edit_description = await tasks.edit_description(data["id"], message.text)
    if edit_description:
        await message.answer("Описание успешно измененно")
        task = await task_info(data["id"])
        await message.answer(f"{task}",
                             reply_markup=await task_edit_kb(data["id"]))

@adm.callback_query(F.data.startswith("task_edit_reward_"))
async def task_edit_reward(callback: CallbackQuery, state: FSMContext):
    await state.set_state(task_edit.reward)
    await state.update_data(id=callback.data.split("_")[-1])
    await callback.message.edit_text("Введите новое вознаграждение для задачи",
                                     reply_markup=await task_back(callback.data.split("_")[-1]))

@adm.message(task_edit.reward)
async def task_edit_reward(message: Message, state: FSMContext):
    data = await state.get_data()
    edit_reward = await tasks.edit_reward(data["id"], message.text)
    if edit_reward:
        await message.answer("Вознаграждение успешно измененно")
        task = await task_info(data["id"])
        await message.answer(f"{task}",
                             reply_markup=await task_edit_kb(data["id"]))

@adm.callback_query(F.data.startswith("task_edit_url_"))
async def tast_edit_url(callback: CallbackQuery, state: FSMContext):
    await state.set_state(task_edit.url)
    await state.update_data(id=callback.data.split("_")[-1])
    await callback.message.edit_text("Введите новое url для задачи",
                                     reply_markup=await task_back(callback.data.split("_")[-1]))

@adm.message(task_edit.url)
async def tast_edit_url(message: Message, state: FSMContext):
    data = await state.get_data()
    edit_url = await tasks.edit_url(data["id"], message.text)
    if edit_url:
        await message.answer("Url успешно измененно")
        task = await task_info(data["id"])
        await message.answer(f"{task}",
                             reply_markup=await task_edit_kb(data["id"]))

@adm.callback_query(F.data.startswith("task_edit_channel_id_"))
async def tast_edit_id(callback: CallbackQuery, state: FSMContext):
    await state.set_state(task_edit.channel_id)
    await state.update_data(id=callback.data.split("_")[-1])
    await callback.message.edit_text("Введите новое id для задачи",
                                     reply_markup=await task_back(callback.data.split("_")[-1]))

@adm.message(task_edit.channel_id)
async def edit_channel_id_fsm(message: Message, state: FSMContext):
    data = await state.get_data()
    edit_channel_id = await tasks.edit_channel_id(data["id"], message.text)
    if edit_channel_id:
        await message.answer("ID успешно измененно")
        task = await task_info(data["id"])
        await message.answer(f"{task}",
                             reply_markup=await task_edit_kb(data["id"]))

@adm.callback_query(F.data.startswith("task_edit_delete_"))
async def task_edit_delete(callback: CallbackQuery, state: FSMContext):
    task = await tasks.get_task(callback.data.split("_")[-1])
    group = task.group_id
    delete = await tasks.delete(callback.data.split("_")[-1])
    if delete:
        await callback.answer("Задание удалено")
        await callback.message.edit_text("Список заданий для группы",
                                         reply_markup=await task_list_group(group, True))

@adm.callback_query(F.data.startswith("task_edit_show_inactive_tasks_"))
@adm.callback_query(F.data.startswith("task_edit_confirm_activate_"))
async def task_edit_show_inactive_tasks(callback: CallbackQuery, state: FSMContext):
    task = await tasks.get_task(callback.data.split("_")[-1])
    group = task.group_id
    swap_active = await tasks.swap_active(callback.data.split("_")[-1])
    if swap_active:
        await callback.answer("Задание убрано с активных")
        await callback.message.edit_text("Список заданий для группы",
                                         reply_markup=await task_list_group(group, True))



@adm.callback_query(F.data.startswith("swow_unactive_"))
async def swow_unactive_task(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text("Список заданий для группы",
                                     reply_markup=await task_list_group(callback.data.split("_")[-1], active=False))


@adm.callback_query(F.data == "groupmain")
async def group_main(callback: CallbackQuery, state: FSMContext):
    text = "👥 Керування групами користувачів"
    await callback.message.edit_text(text,reply_markup= await main_group_kb_inline())



@adm.callback_query(F.data == "back_admin_list")
async def back_admin_list(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text("Добро пожаловать в админку", reply_markup=await main_admin_kb_inline())
    await state.clear()


@adm.callback_query(F.data == "add_group")
async def add_group(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("Введите имя группы")
    await state.set_state(group.title)



@adm.message(group.title)
async def add_group(message: Message, state: FSMContext):
    await state.update_data(title=message.text)
    await message.answer("Введите ид чата куда будут лететь логи")
    await state.set_state(group.chat_id)

@adm.message(group.chat_id)
async def new_group_chat_id(message: Message, state: FSMContext, bot:Bot):
    botme = await bot.get_me()
    data = await state.get_data()
    link = f"https://t.me/{botme.username}?start="

    create_group = await groups.add_group(data['title'],message.text, f"{link}")
    if create_group:
        await message.answer("Группа создана", reply_markup= await main_group_kb_inline())

@adm.callback_query(F.data.startswith("groupinfo_"))
async def groupinfo_(callback: CallbackQuery, state: FSMContext):
    groupinfo = await groups.get_group(callback.data.split("_")[-1])
    count_user = await groups.all_users_count(callback.data.split("_")[-1])
    text = (f"ID: {groupinfo.group_id}\n"
            f"Название: {groupinfo.title}\n"
            f"Количество пользователей: {count_user}\n"
            f"Чат логов: {groupinfo.chat_id}\n"
            f"Ссылка: {groupinfo.link}")
    await callback.message.edit_text(text, reply_markup=await group_info_kb_inline(callback.data.split("_")[-1]))
    await state.clear()

@adm.callback_query(F.data.startswith("groupInfoEditTitle_"))
async def groupInfoEditTitle_(callback: CallbackQuery,state: FSMContext):
    await callback.message.edit_text("Введите новое имя чата",
                                     reply_markup=await back_group_info_kb_inline(callback.data.split("_")[-1]))
    await state.set_state(group.new_title)
    await state.update_data(group_id=callback.data.split("_")[-1])

@adm.message(group.new_title)
async def groupInfoEditTitle_(message: Message,state: FSMContext):
    data = await state.get_data()
    r = await groups.edit_title(data['group_id'],message.text)
    if r:
        await message.answer("Имя чата  изменен",)
        groupinfo = await groups.get_group(data['group_id'])
        count_user = await groups.all_users_count(groupinfo.id)
        text = (f"ID: {groupinfo.group_id}\n"
                f"Название: {groupinfo.title}\n"
                f"Количество пользователей: {count_user}\n"
                f"Чат логов: {groupinfo.chat_id}\n"
                f"Ссылка: {groupinfo.link}")
        await message.answer(text, reply_markup=await group_info_kb_inline(data['group_id']))
        await state.clear()

@adm.callback_query(F.data.startswith("groupInfoEditUrl_"))
async def groupInfoEditUrl_(callback: CallbackQuery,state: FSMContext):
    await callback.message.edit_text("Введите новый ID чата куда будут логи",
                                     reply_markup=await back_group_info_kb_inline(callback.data.split("_")[-1]))
    await state.set_state(group.chat_id_log)
    await state.update_data(group_id=callback.data.split("_")[-1])

@adm.message(group.chat_id_log)
async def groupInfoEditUrl_log(message: Message,state: FSMContext):
    data = await state.get_data()
    r = await groups.edit_chat_id(data['group_id'],message.text)
    if r:
        await message.answer("Чат логов изменен",)
        groupinfo = await groups.get_group(data['group_id'])
        count_user = await groups.all_users_count(groupinfo.id)
        text = (f"ID: {groupinfo.group_id}\n"
                f"Количество пользователей: {count_user}\n"
                f"Чат логов: {groupinfo.chat_id}\n"
                f"Ссылка: {groupinfo.link}")
        await message.answer(text, reply_markup=await group_info_kb_inline(data['group_id']))
        await state.clear()

@adm.callback_query(F.data.startswith("groupInfoDelete_"))
async def groupInfoDelete_(callback: CallbackQuery):
    if await groups.delete(callback.data.split("_")[-1]):
        await callback.answer("Группа успешно удаленна")
        text = "👥 Керування групами користувачів"
        await callback.message.edit_text(text, reply_markup=await main_group_kb_inline())
    else:
        await callback.message.answer("не смог удалить")

@adm.callback_query(F.data == "settings_main")
async def settings_main(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text("Настройки бота",
                                     reply_markup=await setting_main_inline())


@adm.callback_query(F.data.startswith("settings_edit_"))
async def settings_edit__(callback: CallbackQuery, state: FSMContext):
    settings_list = {
        "settings_edit_editmin_withdrawal": {
            "db": "min_withdrawal",
            "text": "Введите новый минимальный вывод",
            "text_complete": "Минимальный вывод успешно изменен"
        },
        "settings_edit_support_text": {
            "db": "support_text",
            "text": "Введите новый текст для support",
            "text_complete": "Текст изменен"
        },
        "settings_edit_setting_understand_button": {
            "db": "understand_button",
            "text": "Введите новый текст для кнопки в главном сообщении",
            "text_complete": "Текст изменен"
        },
        "settings_edit_setting_after_understand": {
            "db": "after_understand",
            "text": "Введите новый текст после кнопки",
            "text_complete": "Текст изменен"
        },
        "settings_edit_setting_welcome": {
            "db": "welcome",
            "text": "Введите новый основной текст",
            "text_complete": "Текст изменен"
        },
        "settings_edit_setting_approve_timer": {
            "db": "approve_timer",
            "text": "Введите количество секунд для auto approve",
            "text_complete": "Таймер изменен"
        },
    }
    await state.set_state(setting.edit)
    for key,value in settings_list.items():
        if key == callback.data:
            await state.update_data(db=value.get("db"), text_complete=value.get("text_complete"))
            await callback.message.edit_text(value.get("text"),
                                             reply_markup=await back_admin_list_inline())

@adm.message(setting.edit)
async def edit_min_withdrawal(message: Message, state: FSMContext):
    data = await state.get_data()
    if await settings.update(data['db'], message.text):
        await message.answer(data["text_complete"])
        await message.answer("Настройки бота",
                                         reply_markup=await setting_main_inline())
        await state.clear()
    else:
        await message.answer("изменить не получилось почему то")

@adm.callback_query(F.data == "swap_auto_approve")
async def swap_auto_approve(callback: CallbackQuery, state: FSMContext):
    setting_auto_approve = int(await settings.get("auto_approve"))
    if setting_auto_approve:
        await settings.update("auto_approve", 0)
    else:
        await settings.update("auto_approve", 1)

    await callback.message.edit_text("Настройки бота",
                                     reply_markup=await setting_main_inline())
    await callback.answer()


@adm.callback_query(F.data == "all_users")
async def all_users(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text("Кому будет рассылать?", reply_markup=await all_users_main())


@adm.callback_query(F.data.startswith("all_users_"))
async def all_users_(callback: CallbackQuery, state: FSMContext):
    option = callback.data.split("_")[-1]
    if option == "ids":
        await state.set_state(all_message.ids)
        await callback.message.answer("Выбрано по ID\nПришлите список ид\n(каждый ид с новой строки)")
    else:
        await callback.message.edit_text("Выберите группу",reply_markup=await all_users_sub_main())
        await state.set_state(all_message.group_id)

@adm.callback_query(all_message.group_id)
async def all_users_group(callback: CallbackQuery, state: FSMContext):
    groupid = callback.data.split("_")[-1]
    await state.update_data(groupid=groupid)
    await state.set_state(all_message.balance)
    await callback.message.answer("Выбрано по Балансу\nПришлите баланс от и до\nПример: 0-100")

@adm.callback_query(F.data.startswith("sendmsg_"))
async def sendmsg_main(callback: CallbackQuery, state: FSMContext):
    groupid = callback.data.split("_")[-1]
    await state.set_state(all_message.group_id)
    await state.update_data(groupid=groupid)
    await callback.message.edit_text("Кому будет рассылать?", reply_markup=await all_users_sub_main())



@adm.message(all_message.ids)
async def all_users_id(message:Message, state: FSMContext):
    ids = message.text.split("\n")
    await message.answer(f"Количество пользователей {len(ids)}")
    await message.answer("Пришли готовый пост и я запущу рассылку")
    await state.set_state(all_message.content)
    await state.update_data(ids=ids)

@adm.message(all_message.balance)
async def all_users_balance(message: Message, state: FSMContext):
    await state.update_data(balance=message.text.split("-"))
    await message.answer("Пришли готовый пост и я запущу рассылку")
    await state.set_state(all_message.content)



@adm.message(all_message.content)
async def all_users_content(message: Message, state: FSMContext):
    data = await state.get_data()
    if data.get('ids'):
        ids = data['ids']
        groupid = data['groupid']
        await state.clear()
        count_true_message = 0
        count_false_message = 0
        await message.answer(f"<b>✅ Запускаю рассылку</b>")
        for id in ids:
            try:
                await message.send_copy(id)
                await asyncio.sleep(.1)
                count_true_message += 1
            except:
                count_false_message += 1

        await message.answer(f"{html.bold('✅ Рассылка завершена')}\n\n"
                             f"Отправлено - {count_true_message}\nОшибок: {count_false_message}")
    elif data.get('balance'):
        start_balance, end_balance = data['balance']
        grpid = data['groupid']
        users_all = await users.users_min_max_balance(int(start_balance), int(end_balance), grpid)
        count_true_message = 0
        count_false_message = 0
        for user in users_all:
            try:
                await message.send_copy(user.chat_id)
                await asyncio.sleep(.1)
                count_true_message += 1
            except:
                count_false_message += 1

        await message.answer(f"{html.bold('✅ Рассылка завершена')}\n\n"
                             f"Отправлено - {count_true_message}\nОшибок: {count_false_message}")



@adm.callback_query(F.data.startswith("swap_auto_id_"))
async def swap_auto_id(callback: CallbackQuery, state: FSMContext):
    id = callback.data.split("_")[-1]
    task = await tasks.get_task(id)
    if await tasks.swap_register_id(id):
        task = await task_info(id)
        await callback.message.edit_text(task,reply_markup=await task_edit_kb(id))

@adm.callback_query(F.data == "edit_balance_user")
async def edit_balance_user(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text("введите ид пользователя и новый баланс\nПример: id:balance",
                                     reply_markup=await cancel_all())
    await state.set_state(edit_user.new_balance)

@adm.message(edit_user.new_balance)
async def edit_balance_user(message:Message, state: FSMContext):
    user_id, balance = message.text.split(":")
    if await users.new_balance(int(user_id), int(balance)):
        await message.answer("Баланс успешно изменен")








