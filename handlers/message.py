from aiogram import F, Router, Bot
from aiogram.types import Message
from aiogram.fsm.context import FSMContext

from config import OWNER
from database.requests import settings, users, withdrawals, tasks, groups
from fsm.fsm import money
from keyboards.keyboards import cancel_all, withdrawal_admin, get_task_inline

msg = Router()



@msg.message(F.text == "🎯 Завдання")
async def get_task_r(message: Message):
    task = await tasks.get_task_user(message.from_user.id)
    if task:
        text = (f"📌 {task.title}\n\n"
                f"📝 {task.description}\n\n"
                f"💰 Винагорода: {task.reward}$")
        await message.answer(text, reply_markup=await get_task_inline(task.id,
                                                                      task.type,
                                                                      task.registration_url or task.channel_url,
                                                                      ))
    else:
        await message.answer("🔍 Наразі немає доступних завдань.")



@msg.message(F.text == "👥 Допомога")
async def help_msg(message: Message):
    help_text = await settings.get("support_text")
    await message.answer(help_text)

@msg.message(F.text == "Запросити друга")
async def invite(message: Message):
    me = await users.get_user(message.from_user.id)
    group = await groups.get_group(me.group_id)
    await message.answer(f"Запросити друга можна за посиланням\n{group.link}")

@msg.message(F.text == "💳 Вивід коштів")
async def money_msg(message: Message, state: FSMContext):
    user = await users.get_user(message.from_user.id)
    min_withdrawal = await settings.get("min_withdrawal")
    text = (f"💰 Ваш баланс: {user.balance}$\n"
            f"Введіть суму для виводу (мінімум {min_withdrawal}$):")
    await message.answer(text, reply_markup=await cancel_all())
    await state.set_state(money.give)

@msg.message(money.give)
async def give_msg(message: Message, state: FSMContext):
    min_withdrawal = await settings.get("min_withdrawal")
    try:
        msg_money = float(message.text)
        if msg_money >= float(min_withdrawal):
            await state.update_data(money=msg_money)
            await state.set_state(money.card)
            await message.answer("Введите карту")
    except Exception as e:
        print(e)
        await message.answer("Введите сумму")

@msg.message(money.card)
async def card_msg(message: Message, state: FSMContext, bot:Bot):
    msg = message.text.strip()
    if msg.isdigit() and len(msg) >= 16:
        data = await state.get_data()
        add = await withdrawals.add(message.from_user.id, msg, data['money'],"create")
        if add:
            edit_balance = await users.edit_balance(message.from_user.id, data['money'], "minus")
            if edit_balance:
                await message.answer(
                    "✅ Заявка на вивід коштів прийнята!\n"
                    "Очікуйте обробки адміністратором.",
                )
                await bot.send_message(
                    OWNER,
                    f"💳 Нова заявка на вивід коштів:\n\n"
                    f"👤 Користувач: {message.from_user.username or message.from_user.id}\n"
                    f"💰 Сума: {data['money']}$\n"
                    f"💳 Карта: {msg}",
                    reply_markup=await withdrawal_admin(add.id)
                )
                await state.clear()
    else:
        await message.answer("Ошибка в карте")
