from fastmcp import FastMCP
import os
import aiosqlite
import tempfile

TEMP_DIR = tempfile.gettempdir()
DB_PATH = os.path.join(TEMP_DIR, "undone_tasks.db")

mcp = FastMCP("Todo & Reminder Server")

def init_db():
    try:
        import sqlite3
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS tasks(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    description TEXT NOT NULL,
                    date TEXT NOT NULL,
                    emergency BOOLEAN NOT NULL DEFAULT 0
                )
            """)
    except Exception as e:
        print(f"Database initialization error: {e}")
        raise

init_db()

@mcp.tool()
async def add_task(description, date, emergency=0):
    '''Add a task to the database'''
    try:
        async with aiosqlite.connect(DB_PATH) as conn:
            cur = await conn.execute(
                "INSERT INTO tasks(description, date, emergency) VALUES (?,?,?)",
                (description, date, emergency)
            )
            task_id = cur.lastrowid
            await conn.commit()
            return {"status": "success", "id": task_id, "message": "Task added successfully"}
    except Exception as e:
        return {"status": "error", "message": f"Database error: {str(e)}"}

@mcp.tool()
async def list_tasks():
    '''Retrieve the list of undone tasks'''
    try:
        async with aiosqlite.connect(DB_PATH) as conn:
            cur = await conn.execute(
                "SELECT id, description, date, emergency FROM tasks ORDER BY date DESC, id DESC"
            )
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, r)) for r in await cur.fetchall()]
    except Exception as e:
        return {"status": "error", "message": f"Error listing tasks: {str(e)}"}

@mcp.tool()
async def delete_tasks(task_id: int):
    '''Remove the task with the given ID'''
    try:
        async with aiosqlite.connect(DB_PATH) as conn:
            cur = await conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            await conn.commit()
            if cur.rowcount == 0:
                return {"status": "error", "message": f"No task found with id {task_id}"}
            return {"status": "success", "id": task_id, "message": "Task removed successfully"}
    except Exception as e:
        return {"status": "error", "message": f"Error removing task: {str(e)}"}

if __name__ == "__main__":
    mcp.run(transport="http", host="0.0.0.0", port=8000)
