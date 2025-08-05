from aiogram.fsm.state import State, StatesGroup


class new_task_fsm(StatesGroup):
    group_id = State()
    name = State()
    description = State()
    channel_id = State()
    registration_id = State()
    reward = State()
    url = State()

class task_edit(StatesGroup):
    name = State()
    description = State()
    reward = State()
    url = State()
    channel_id = State()

class group(StatesGroup):
    title = State()
    chat_id = State()
    info = State()
    chat_id_log = State()
    new_title = State()

class setting(StatesGroup):
    edit = State()

class money(StatesGroup):
    give = State()
    card = State()

class taskcomplete(StatesGroup):
    complete = State()
    id = State()

class all_message(StatesGroup):
    ids = State()
    balance = State()
    content = State()
    group_id = State()

class edit_user(StatesGroup):
    new_balance = State()
