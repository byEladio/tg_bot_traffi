from aiogram import Router, html
from aiogram.types import Message
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext

from database.requests import users, groups, settings, tasks
from keyboards.keyboards import main_kb_inline



cmd = Router()

@cmd.message(CommandStart())
async def command_start_handler(message: Message, command:Command,state: FSMContext) -> None:
    welcome_text = await settings.get("welcome")

    await state.clear()
    if command.args and command.args.isdigit():
        group = await groups.get_group(command.args)
        if group:
            await users.set_user(message.from_user.id, message.from_user.username, command.args, "ua")
            await message.answer(welcome_text,
                                 reply_markup=await main_kb_inline())
        else:
            await message.answer("Ваша ссылка не верная")
    else:
        get_user = await users.get_user(message.from_user.id)
        if get_user:
            await message.answer(welcome_text, reply_markup=await main_kb_inline())
        else:
            await message.answer("Доступ только по приглашению")


@cmd.message(Command("create_setting"))
async def command_create_setting(message: Message, command:Command,state: FSMContext) -> None:
    if await settings.init_defaults():
        await message.answer("Базовые настройки готовы")





