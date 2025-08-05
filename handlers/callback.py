import asyncio

from aiogram import Router, F, Bot
from aiogram.types import CallbackQuery, ChatMemberLeft, Message
from aiogram.fsm.context import FSMContext

from keyboards.keyboards import main_kb_reply, cancel_all, complete_task, auto_complete_task
from database.requests import settings, withdrawals, users, tasks, completed_tasks, groups
from config import CHECK_BOT, OWNER
from fsm.fsm import taskcomplete

call = Router()


@call.callback_query(F.data == "understand")
async def understand(callback: CallbackQuery):
    after_understand = await settings.get("after_understand")
    await callback.answer()
    await callback.message.answer(after_understand,reply_markup=await main_kb_reply(callback.from_user.id))

@call.callback_query(F.data == "cancel_all")
async def cancel_all(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("❌ Виведення коштів скасовано")
    await callback.answer()

@call.callback_query(F.data.startswith("withdrawalAccept_"))
async def withdrawal_accept(callback: CallbackQuery, state: FSMContext, bot:Bot):
    if await withdrawals.update_status(callback.data.split('_')[-1], "completed"):
        get = await withdrawals.get(callback.data.split('_')[-1])
        text = callback.message.text + "\n\n✅ Підтверджено"
        await callback.message.edit_text(text)
        await bot.send_message(get.chat_id,"✅ Вивід коштів підтверджено! Очікуйте надходження коштів на вашу карту.")

@call.callback_query(F.data.startswith("withdrawalCancel_"))
async def withdrawalCancel_(callback: CallbackQuery, state: FSMContext, bot:Bot):
    if await withdrawals.update_status(callback.data.split('_')[-1], "cancelled"):
        get = await withdrawals.get(callback.data.split('_')[-1])
        text = callback.message.text + "\n\n❌ Відхилено"
        await callback.message.edit_text(text)
        if await users.edit_balance(get.chat_id, get.amount, "plus"):
            await bot.send_message(
                get.chat_id,
                f"❌ Вивід коштів відхилено.\n"
                f"💰 {get.amount}$ повернуто на ваш баланс."
            )
        else:
            await callback.message.answer("Не удалось вернуть баланс")


@call.callback_query(F.data.startswith("check_complete_task_"))
async def check_complete_task_(callback: CallbackQuery, state: FSMContext, bot:Bot):
    task =await tasks.get_task(callback.data.split('_')[-1])
    async with Bot(token=CHECK_BOT) as bot_check:
       try:
           r = await bot_check.get_chat_member(chat_id=task.channel_id, user_id=callback.from_user.id)
           if r.status != "left":
               await completed_tasks.set(callback.from_user.id, task.id)
               if await users.edit_balance(callback.from_user.id, task.reward, "plus"):
                   await callback.message.answer(
                       f"✅ Завдання виконано!\n"
                       f"Нараховано: {task.reward}$",
                       reply_markup=await main_kb_reply(callback.from_user.id)
                   )
                   await callback.message.delete()
           else:
               await callback.answer(
                   "❌ Ви не підписані на канал. Спочатку підпишіться, а потім спробуйте ще раз.",
                   show_alert=True
               )
       except Exception as e:
           await bot.send_message(OWNER, f"Ошибка с заданием\n"
                                         f"{task.title}\n"
                                         f"\n\n{e}")

@call.callback_query(F.data.startswith("check_complete_registration_task_"))
async def check_complete_registration_task_(callback: CallbackQuery, state: FSMContext, bot:Bot):
    text = (f"📸 Будь ласка, надішліть скріншот реєстрації.\n\n"
            f"❗️ Скріншот має показувати, що ви успішно зареєструвались на сайті.")
    await state.set_state(taskcomplete.complete)
    await state.update_data(taskid=callback.data.split('_')[-1],user_id=callback.from_user.id)
    await callback.message.answer(text)
    await callback.answer()

@call.message(F.photo, taskcomplete.complete)
async def complete_task_photo(message: Message, state: FSMContext, bot:Bot):
    data = await state.get_data()
    taskid = data['taskid']
    chatid = data['user_id']
    taskinfo = await tasks.get_task(taskid)
    groupid = await groups.get_group(taskinfo.group_id)

    text = (f"📸 Новий скріншот реєстрації\n\n"
            f"👤 Користувач: @{message.from_user.username or 'нет юзернейма'}\n"
            f"🆔 Telegram ID: {message.from_user.id}\n"
            f"🔗 Посилання для реєстрації: {taskinfo.registration_url}\n"
            f"📌 Завдання ID: {taskinfo.id} - {taskinfo.title}\n")
    auto_approve = await settings.get("auto_approve")
    replykb = await complete_task(taskid, chatid, timer=auto_approve)
    if int(taskinfo.registration_id):
        await state.update_data(photo=message.photo[-1].file_id)
        await state.set_state(taskcomplete.id)
        await message.answer("Введите ид с сайта.")
    else:
        await message.reply("✅ Скріншот відправлено на перевірку")
        try:
            await bot.send_photo(chat_id=groupid.chat_id, photo=message.photo[-1].file_id, caption=text)
        except Exception as e:
            await bot.send_message(OWNER, f"Ошибка отправление логов в чат\n{e}")
        try:
            await bot.send_photo(chat_id=OWNER, photo=message.photo[-1].file_id, caption=text, reply_markup=replykb)
        except Exception as e:
            await bot.send_message(OWNER, f"Ошибка отправление логов в чат\n{e}")
        await state.clear()

@call.message(F.text, taskcomplete.id)
async def complete_task_id(message: Message, state: FSMContext, bot:Bot):
    await message.reply("✅ завданя відправлено на перевірку")
    data = await state.get_data()
    taskid = data['taskid']
    chatid = data['user_id']
    regid = message.text
    photo = data['photo']
    taskinfo = await tasks.get_task(taskid)
    groupid = await groups.get_group(taskinfo.group_id)
    text = (f"📸 Новий скріншот реєстрації\n\n"
            f"👤 Користувач: @{message.from_user.username or 'нет юзернейма'}\n"
            f"🆔 Telegram ID: {message.from_user.id}\n"
            f"🆔 Регистрация ID: {regid}\n"
            f"🔗 Посилання для реєстрації: {taskinfo.registration_url}\n"
            f"📌 Завдання ID: {taskinfo.id} - {taskinfo.title}\n")
    auto_approve = int(await settings.get("auto_approve"))
    approve_timer = await settings.get("approve_timer")
    replykb = await complete_task(taskid, chatid, timer=approve_timer)
    await state.clear()
    try:
        await bot.send_photo(chat_id=groupid.chat_id, photo=photo, caption=text)
    except Exception as e:
        await bot.send_message(OWNER, f"Ошибка отправление логов в чат\n{e}")
    try:
        timer = int(approve_timer)
        count = 0
        msg = await bot.send_photo(chat_id=OWNER, photo=photo, caption=text, reply_markup=replykb)
        if auto_approve:
            while count < timer:
                await asyncio.sleep(1)
                count += 1
                if timer % 2 == 0:
                    replykb = await complete_task(taskid, chatid, timer=timer - count)
                    await msg.edit_reply_markup(reply_markup=replykb)

            if await completed_tasks.set(chatid,taskid):
                await msg.edit_reply_markup(reply_markup=await auto_complete_task("Задание принято автоматически"))
                if await users.edit_balance(chatid, taskinfo.reward, "plus"):
                    text = f"✅ Ваше завдання підтверджено!\n💰 Нараховано {taskinfo.reward} $"
                    await bot.send_message(chatid, text,reply_markup=await main_kb_reply(chatid))

    except Exception as e:
        await bot.send_message(OWNER, f"Ошибка отправление  в админ чат\n{e}")


@call.callback_query(F.data.startswith("complete_task_"))
async def complete_task_(callback: CallbackQuery, state: FSMContext, bot:Bot):
    taskid = callback.data.split('_')[-1]
    chatid = callback.data.split('_')[-2]
    compl = int(callback.data.split('_')[-3])
    taskinfo = await tasks.get_task(taskid)
    if compl:
        if await completed_tasks.set(chatid, taskid):
            await callback.message.edit_reply_markup(
                reply_markup=await auto_complete_task("Задание принято автоматически"))
            if await users.edit_balance(chatid, taskinfo.reward, "plus"):
                text = f"✅ Ваше завдання підтверджено!\n💰 Нараховано {taskinfo.reward} $"
                await bot.send_message(chatid, text, reply_markup=await main_kb_reply(chatid))
                await callback.message.edit_reply_markup(
                    reply_markup=await auto_complete_task(f"✅{callback.from_user.first_name}"))
    else:
        text = f"❌ Ваш скріншот для завдання '{taskinfo.title}' відхилено.\nСпробуйте ще раз, переконавшись, що виконали всі вимоги."
        await bot.send_message(chatid, text, reply_markup=await main_kb_reply(chatid))
        await callback.message.edit_reply_markup(
            reply_markup=await auto_complete_task(f"❌{callback.from_user.first_name}"))
