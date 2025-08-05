from sqlalchemy import select, func
from decimal import Decimal
from datetime import datetime

from database.models import async_session, Setting
from database.models import User, Group, Task, Withdrawal, Completed_tasks


class UserService:
    def __init__(self, session_factory):
        self.session_factory = session_factory

    @staticmethod
    async def _get_user_by_chat_id(session,chat_id):
        return await session.scalar(select(User).where(User.chat_id == chat_id))

    async def set_user(self, chat_id, username, group_id, language):
        async with self.session_factory() as session:
            user = await self._get_user_by_chat_id(session, chat_id)
            if not user:
                today = datetime.today()
                session.add(User(
                    chat_id=chat_id,
                    username=username,
                    registration=f"{today.day}.{today.month}.{today.year}",
                    group_id=group_id,
                    language=language,
                ))
                await session.commit()
                return True
            return False

    async def get_user(self, chat_id):
        async with self.session_factory() as session:
            user = await self._get_user_by_chat_id(session, chat_id)
            if not user:
                return None
            return user

    async def edit_balance(self, chat_id,money,what):
        async with self.session_factory() as session:
            user = await self._get_user_by_chat_id(session, chat_id)
            if user:
                if what == "plus":
                    user.balance += Decimal(money)
                else:
                    user.balance -= Decimal(money)
                await session.commit()
                return True
            return False

    async def new_balance(self, chat_id,money):
        async with self.session_factory() as session:
            user = await self._get_user_by_chat_id(session, chat_id)
            if user:
                user.balance = Decimal(money)
                await session.commit()
                return True
            return False

    async def users_min_max_balance(self, min_balance, max_balance, group_id):
        async with self.session_factory() as session:
            users_all = await session.scalars(select(User).where(User.balance >= min_balance,
                                                                   User.balance <= max_balance,
                                                                   User.group_id == group_id))
            return users_all.all()


class GroupService:
    def __init__(self, session_factory):
        self.session_factory = session_factory

    @staticmethod
    async def _get_group_by_group_id(session,group_id):
        return await session.scalar(select(Group).where(Group.group_id == group_id))

    @staticmethod
    async def _get_max_position_in_group(session):
        return await session.scalar(
            select(func.max(Group.group_id))
        )

    async def add_group(self,title, chat_id, link):
        async with self.session_factory() as session:
            maxgroup = await self._get_max_position_in_group(session)
            idgroup = (maxgroup or 0) + 1
            session.add(Group(
                title = title,
                group_id=idgroup,
                chat_id=chat_id,
                link=f"{link}{idgroup}"
            ))
            await session.commit()
            return True

    async def edit_chat_id(self, id, chat_id):
        async with self.session_factory() as session:
            group = await self._get_group_by_group_id(session,id)
            if group:
                group.chat_id = chat_id
                await session.commit()
                return True
            return False

    async def edit_title(self, id, title):
        async with self.session_factory() as session:
            group = await self._get_group_by_group_id(session,id)
            if group:
                group.title = title
                await session.commit()
                return True
            return False

    async def get_group(self, group_id):
        async with self.session_factory() as session:
            group = await self._get_group_by_group_id(session, group_id)
            if not group:
                return None
            return group

    async def get_all(self):
        async with self.session_factory() as session:
            result = await session.scalars(select(Group))
            return result.all()

    async def delete(self, id):
        async with self.session_factory() as session:
            group = await self._get_group_by_group_id(session, id)
            if group:
                await session.delete(group)
                await session.commit()
                return True
            return False

    async def all_users_count(self, id):
        async with self.session_factory() as session:
            return await session.scalar(select(func.count(User.id)).where(User.group_id == id))

class TaskService:
    def __init__(self, session_factory):
        self.session_factory = session_factory

    @staticmethod
    async def _get_task_by_id(session,id):
        return await session.scalar(select(Task).where(Task.id == id))

    @staticmethod
    async def _get_task_by_position(session,position,group_id):
        return await session.scalar(select(Task).where(Task.position == position).where(Task.group_id == group_id))


    @staticmethod
    async def _get_max_position_in_group(session,group_id):
        return await session.scalar(
                select(func.max(Task.position)).where(Task.group_id == group_id)
            )



    async def _reposition_group(self,session, id):
        main_task = await self._get_task_by_id(session,id)
        next_tasks = await session.scalars(select(Task).where(Task.group_id == main_task.group_id,
                                                              Task.position > main_task.position).order_by(Task.position))
        tasks_all = next_tasks.all()
        for next_task in tasks_all:
            next_task.position -= 1
        await session.commit()
        return True





    async def add_task(self, types, title, description, reward,group_id,registration_id = None, channel_id = None,
                       channel_url=None, registration_url=None):
        async with self.session_factory() as session:
            max_position = await self._get_max_position_in_group(session,group_id)
            next_position = (max_position or 0) + 1
            new_task = Task(
                type=types,
                title=title,
                description=description,
                reward=reward,
                position=next_position,
                group_id=group_id,
                registration_id = registration_id,
                channel_id = channel_id,
                channel_url=channel_url,
                registration_url=registration_url,
                active=1
            )

            session.add(new_task)
            await session.commit()
            return new_task

    async def get_task(self, id):
        async with self.session_factory() as session:
            task = await self._get_task_by_id(session, id)
            if task:
                return task
            return None

    async def get_task_user(self, chat_id):
        async with self.session_factory() as session:
            user = await users.get_user(chat_id)
            stmt = (
                select(Task)
                .outerjoin(
                    Completed_tasks,
                    (Completed_tasks.task_id == Task.id) & (Completed_tasks.chat_id == chat_id)
                )
                .where(Completed_tasks.task_id == None, Task.active > 0,
                       Task.group_id == user.group_id).order_by(Task.position) # Только те, которых нет у пользователя
            )
            result = await session.scalar(stmt)
            if result:
                return result
            return None


    async def get_all_group_active(self, id):
        async with self.session_factory() as session:
            result = await session.scalars(select(Task).where(Task.group_id == id).where(Task.active > 0).order_by(Task.position))
            return result.all()

    async def get_all_group_unactive(self, id):
        async with self.session_factory() as session:
            result = await session.scalars(select(Task).where(Task.group_id == id).where(Task.active == 0).order_by(Task.position))
            return result.all()

    async def swap_top(self,id):
        async with self.session_factory() as session:
            main_task = await self._get_task_by_id(session,id)
            sub_task = await self._get_task_by_position(session,main_task.position - 1, main_task.group_id)

            if main_task.position == 1:
                return False

            old_position = main_task.position
            main_task.position = sub_task.position
            sub_task.position = old_position
            await session.commit()
            return True

    async def swap_bottom(self,id):
        async with self.session_factory() as session:
            main_task = await self._get_task_by_id(session,id) #2
            sub_task = await self._get_task_by_position(session,main_task.position + 1, main_task.group_id) #3
            max_position_in_group = await self._get_max_position_in_group(session,main_task.group_id)

            if main_task.position == max_position_in_group:
                return False

            old_position = main_task.position # 2
            main_task.position = sub_task.position # 2 -> 3
            sub_task.position = old_position #3 -> 2
            await session.commit()
            return True

    async def edit_name(self, id, name):
        async with self.session_factory() as session:
            task = await self._get_task_by_id(session,id)
            if task:
                task.title = name
                await session.commit()
                return True
            return False
    async def edit_description(self, id, description):
        async with self.session_factory() as session:
            task = await self._get_task_by_id(session,id)
            if task:
                task.description = description
                await session.commit()
                return True
            return False

    async def edit_reward(self, id, reward):
        async with self.session_factory() as session:
            task = await self._get_task_by_id(session,id)
            if task:
                task.reward = reward
                await session.commit()
                return True
            return False

    async def edit_url(self, id, url):
        async with self.session_factory() as session:
            task = await self._get_task_by_id(session,id)
            if task:
                if task.channel_url:
                    task.channel_url = url
                else:
                    task.registration_url = url
                await session.commit()
                return True
            return False

    async def edit_channel_id(self, id, channel_id):
        async with self.session_factory() as session:
            task = await self._get_task_by_id(session,id)
            if task:
                task.channel_id = channel_id
                await session.commit()
                return True
            return False

    async def delete(self, id):
        async with self.session_factory() as session:
            task = await self._get_task_by_id(session,id)
            if task:
                await session.delete(task)
                await session.commit()
                return True
            return False

    async def swap_active(self, id):
        async with self.session_factory() as session:
            task = await self._get_task_by_id(session,id)
            group_id = task.group_id
            if task:
                if task.active == 1:
                    task.active = 0
                    await self._reposition_group(session, id)
                    task.position = 0
                else:
                    task.active = 1
                    max_position = await self._get_max_position_in_group(session, group_id)
                    task.position = max_position + 1

                await session.commit()
                return True
            return False

    async def swap_register_id(self, id):
        async with self.session_factory() as session:
            task = await self._get_task_by_id(session,id)
            if task:
                if int(task.registration_id) == 1:
                    task.registration_id = 0
                else:
                    task.registration_id = 1
                await session.commit()
                return True
            return False

class SettingService:
    def __init__(self, session_factory):
        self.session_factory = session_factory


    async def init_defaults(self):
        await self.set("min_withdrawal", 0)
        await self.set("support_text", "test")
        await self.set("auto_approve", "1")
        await self.set("understand_button", "Кнопка ")
        await self.set("after_understand", "Текст после кнопки")
        await self.set("welcome", 'Lorem Ipsum - это текст-"рыба", часто используемый в печати и вэб-дизайне. Lorem Ipsum является стандартной "рыбой" для текстов на латинице с начала XVI века. В то время некий безымянный печатник создал большую коллекцию размеров и форм шрифтов, используя Lorem Ipsum для распечатки образцов. Lorem Ipsum не только успешно пережил без заметных изменений пять веков, но и перешагнул в электронный дизайн. Его популяризации в новое время послужили публикация листов Letraset с образцами Lorem Ipsum в 60-х годах и, в более недавнее время, программы электронной вёрстки типа Aldus PageMaker, в шаблонах которых используется Lorem Ipsum.')
        await self.set("approve_timer", '30')
        return True


    @staticmethod
    async def _get_setting_by_name(session, name):
        return await session.scalar(select(Setting).where(Setting.name == name))


    async def set(self,name,value):
        async with self.session_factory() as session:
            setting = await self._get_setting_by_name(session,name)
            if not setting:
                session.add(
                    Setting(
                        name=name,
                        value=value,
                    )
                )
                await session.commit()
                return True
            return False

    async def get(self,name):
        async with self.session_factory() as session:
            setting = await self._get_setting_by_name(session,name)
            if setting:
                return setting.value
            return None

    async def update(self,name,value):
        async with self.session_factory() as session:
            setting = await self._get_setting_by_name(session,name)
            if setting:
                setting.value = value
                await session.commit()
                return True
            return False

class WithdrawalService:
    def __init__(self, session_factory):
        self.session_factory = session_factory

    async def add(self, chat_id, card, amount, status):
        today = datetime.today()
        async with self.session_factory() as session:
            new_withdrawal = Withdrawal(
                chat_id=chat_id,
                card=card,
                amount=amount,
                status=status,
                create=f"{today.day}.{today.month}.{today.year}",
            )
            session.add(new_withdrawal)
            await session.commit()
            await session.refresh(new_withdrawal)
            return new_withdrawal

    async def update_status(self,id, status):
        async with self.session_factory() as session:
            withdrawal = await session.scalar(select(Withdrawal).where(Withdrawal.id == id))
            if withdrawal:
                withdrawal.status = status
                await session.commit()
                return True
            return False
    async def get(self,id):
        async with self.session_factory() as session:
            withdrawal = await session.scalar(select(Withdrawal).where(Withdrawal.id == id))
            if withdrawal:
                return withdrawal
            return None

class CompletedTasksService:
    def __init__(self, session_factory):
        self.session_factory = session_factory

    async def set(self, chat_id, task_id):
        async with self.session_factory() as session:
            completed = await session.scalar(select(Completed_tasks).where(Completed_tasks.chat_id == chat_id,
                                                                    Completed_tasks.task_id == task_id))
            if not completed:
                session.add(Completed_tasks(chat_id=chat_id, task_id=task_id))
                await session.commit()
                return True
            return False











users = UserService(async_session)
groups = GroupService(async_session)
tasks = TaskService(async_session)
settings = SettingService(async_session)
withdrawals = WithdrawalService(async_session)
completed_tasks = CompletedTasksService(async_session)