import sqlite3

old_conn = sqlite3.connect("bot_database.db")
new_conn = sqlite3.connect("database.sqlite3")

old_cursor = old_conn.cursor()
new_cursor = new_conn.cursor()

# old_cursor.execute("SELECT * FROM users")
# users = old_cursor.fetchall()
#
# for user in users:
#     id, username, balance, date, phone, group = user
#     new_cursor.execute("""
#                        INSERT INTO users (chat_id, username, balance, registration, phone, group_id, language)
#                        VALUES (?, ?, ?, ?, ?, ?,?)
#                        """, (id,username,balance,date,phone,1,"ua"))
# new_conn.commit()


# old_cursor.execute("SELECT * FROM tasks")
# tasks = old_cursor.fetchall()
# for task in tasks:
#     id, types, title,desctiption,reward,channel,url,position,active,invite_link,user_id,url2 = task
#     new_cursor.execute("""
#                        INSERT INTO tasks (type,title,description,reward,registration_url,registration_id,position,group_id,active)
#                            VALUES (?,?,?,?,?,?,?,?,?)""", (types,title,desctiption,reward,url,user_id,0,1,0))
# new_conn.commit()

old_cursor.execute("SELECT * FROM tasks")
tasks = old_cursor.fetchall()

count = 0
tasks_old_new = {
    46:4,
    47:5,
    48:6,
    49:7,
    50:8,
    66:9,
    67:10,
    68:11,
    69:12,
    70:13,
    71:14,
}

for task in tasks:
    old_id = task[0]
    new_id = tasks_old_new.get(task[0])
    old_cursor.execute("SELECT * FROM completed_tasks WHERE task_id=?", (old_id,))
    users = old_cursor.fetchall()
    for user in users:
        user_id, task_id = user
        new_cursor.execute("""
                                INSERT INTO completed_tasks (chat_id, task_id)
                                VALUES (?,?)
                                """, (user_id, new_id))
    new_conn.commit()
