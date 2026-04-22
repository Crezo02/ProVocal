import psycopg2
import psycopg2.extras  
import datetime
import sys


DB_NAME = "call_center"
DB_USER = "postgres"
DB_PASS = "SROY"  
DB_HOST = "localhost"
DB_PORT = "5432"

def get_db_connection():
    """Establishes a connection to the PostgreSQL database."""
    try:
        conn = psycopg2.connect(
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASS,
            host=DB_HOST,
            port=DB_PORT
        )
        return conn
    except psycopg2.OperationalError as e:
        print(f"\n--- FATAL ERROR: Could not connect to PostgreSQL database. ---")
        print(f"Please check your connection details in the script and ensure:")
        print(f"1. The PostgreSQL server is running on {DB_HOST}:{DB_PORT}.")
        print(f"2. The database '{DB_NAME}' exists.")
        print(f"3. The user '{DB_USER}' and password are correct.")
        print(f"Details: {e}")
        sys.exit(1) 

def setup_database():
    """Creates all necessary tables and initializes the round-robin state."""
    
    
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                print("Setting up database...")
                
                
                cursor.execute("""
                CREATE TABLE IF NOT EXISTS agents (
                    agent_id SERIAL PRIMARY KEY,
                    name TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'offline',  -- 'offline', 'available', 'on_call'
                    age INTEGER DEFAULT NULL,
                    gender TEXT DEFAULT NULL
                );
                """)
                
                
                cursor.execute("""
                CREATE TABLE IF NOT EXISTS call_logs (
                    call_id SERIAL PRIMARY KEY,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    assigned_agent_id INTEGER,
                    call_status TEXT NOT NULL, -- 'assigned', 'missed'
                    FOREIGN KEY (assigned_agent_id) REFERENCES agents (agent_id)
                );
                """)
                
                
                cursor.execute("""
                CREATE TABLE IF NOT EXISTS round_robin_state (
                    state_id INTEGER PRIMARY KEY,
                    last_assigned_index INTEGER NOT NULL DEFAULT -1
                );
                """)
                
                
                cursor.execute("""
                INSERT INTO round_robin_state (state_id, last_assigned_index)
                VALUES (1, -1)
                ON CONFLICT(state_id) DO NOTHING;
                """)
                
                # Create call queue table
                cursor.execute("""
                CREATE TABLE IF NOT EXISTS call_queue (
                    queue_id SERIAL PRIMARY KEY,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status TEXT NOT NULL DEFAULT 'waiting'  -- 'waiting', 'assigned'
                );
                """)
                
                # Add age and gender columns if they don't exist (for existing databases)
                try:
                    cursor.execute("""
                    ALTER TABLE agents 
                    ADD COLUMN IF NOT EXISTS age INTEGER DEFAULT NULL,
                    ADD COLUMN IF NOT EXISTS gender TEXT DEFAULT NULL;
                    """)
                except Exception:
                    pass  # Columns might already exist
                
                conn.commit()
        
        print("Database setup complete.")

    except Exception as e:
        print(f"Error during database setup: {e}")


def add_agent(name, age=None, gender=None):
    """Adds a new agent to the database with 'offline' status."""
   
    sql = "INSERT INTO agents (name, age, gender) VALUES (%s, %s, %s)"
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, (name, age, gender))
        conn.commit()
        print(f"Added agent: {name}")
    except Exception as e:
        conn.rollback()
        print(f"Error adding agent: {e}")
        raise
    finally:
        conn.close()

def update_agent_info(agent_id, name=None, age=None, gender=None):
    """Updates agent information."""
    updates = []
    values = []
    
    if name is not None:
        updates.append("name = %s")
        values.append(name)
    if age is not None:
        updates.append("age = %s")
        values.append(age)
    if gender is not None:
        updates.append("gender = %s")
        values.append(gender)
    
    if not updates:
        return
    
    values.append(agent_id)
    sql = f"UPDATE agents SET {', '.join(updates)} WHERE agent_id = %s"
    
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql, values)
        conn.commit()
    print(f"Updated agent {agent_id} info")

def set_agent_status(agent_id, status):
    """Updates an agent's status (e.g., 'available', 'on_call', 'offline')."""
    sql = "UPDATE agents SET status = %s WHERE agent_id = %s"
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, (status, agent_id))
        conn.commit()
        print(f"Set agent {agent_id} to {status}")
    except Exception as e:
        conn.rollback()
        print(f"Error updating agent status: {e}")
        raise
    finally:
        conn.close()

def delete_agent(agent_id):
    """Deletes an agent from the database."""
    conn = get_db_connection()
    try:
        conn.autocommit = False  # Use explicit transactions
        with conn.cursor() as cursor:
            # First, set foreign keys to NULL in call_logs to handle constraint
            update_logs_sql = "UPDATE call_logs SET assigned_agent_id = NULL WHERE assigned_agent_id = %s"
            cursor.execute(update_logs_sql, (agent_id,))
            
            # Then delete the agent
            delete_sql = "DELETE FROM agents WHERE agent_id = %s"
            cursor.execute(delete_sql, (agent_id,))
            rows_deleted = cursor.rowcount
            
            conn.commit()
            
            if rows_deleted > 0:
                print(f"Deleted agent {agent_id}")
                return True
            else:
                print(f"Agent {agent_id} not found")
                return False
    except Exception as e:
        conn.rollback()
        print(f"Error deleting agent {agent_id}: {e}")
        raise
    finally:
        conn.close()


def get_next_available_agent():
    """
    Finds the next available agent using the Round-Robin algorithm.
    Returns the agent's full row object or None if no one is available.
    """
    get_agents_sql = "SELECT * FROM agents WHERE status = 'available' ORDER BY agent_id"
    get_state_sql = "SELECT last_assigned_index FROM round_robin_state WHERE state_id = 1"
    update_state_sql = "UPDATE round_robin_state SET last_assigned_index = %s WHERE state_id = 1"
    
    with get_db_connection() as conn:
        conn.autocommit = False
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
            
            # Get available agents
            cursor.execute(get_agents_sql)
            available_agents = cursor.fetchall()
            
            if not available_agents:
                return None 

            # Get last assigned index
            cursor.execute(get_state_sql)
            state_result = cursor.fetchone()
            
            if state_result:
                last_index = state_result['last_assigned_index']
            else:
                # Initialize if state doesn't exist
                last_index = -1
            
            # Ensure last_index is valid (reset if out of bounds)
            if last_index < 0 or last_index >= len(available_agents):
                last_index = -1
            
            # Calculate next index using round-robin
            next_index = (last_index + 1) % len(available_agents)
            selected_agent = available_agents[next_index]
            
            # Update the state
            cursor.execute(update_state_sql, (next_index,))
            conn.commit()
            
            return selected_agent

def log_call(agent_id, status):
    """Logs a call attempt in the call_logs table."""
    sql = "INSERT INTO call_logs (timestamp, assigned_agent_id, call_status) VALUES (%s, %s, %s)"
    timestamp = datetime.datetime.now()
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, (timestamp, agent_id, status))
        conn.commit()
        print(f"Logged call: status={status}, agent_id={agent_id}")
    except Exception as e:
        conn.rollback()
        print(f"Error logging call: {e}")
        raise
    finally:
        conn.close()



def add_call_to_queue():
    """Adds a call to the queue when no agents are available."""
    sql = "INSERT INTO call_queue (timestamp, status) VALUES (%s, %s) RETURNING queue_id"
    timestamp = datetime.datetime.now()
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql, (timestamp, 'waiting'))
            queue_id = cursor.fetchone()[0]
            conn.commit()
    return queue_id

def get_next_queued_call():
    """Gets the oldest waiting call from the queue."""
    sql = "SELECT * FROM call_queue WHERE status = 'waiting' ORDER BY timestamp ASC LIMIT 1"
    with get_db_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
            cursor.execute(sql)
            return cursor.fetchone()

def assign_queued_call(queue_id, agent_id):
    """Assigns a queued call to an agent."""
    update_queue_sql = "UPDATE call_queue SET status = 'assigned' WHERE queue_id = %s"
    with get_db_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(update_queue_sql, (queue_id,))
            conn.commit()
    log_call(agent_id, 'assigned')
    print(f"Queued call {queue_id} assigned to agent {agent_id}")

def get_call_queue():
    """Returns all calls currently waiting in the queue."""
    sql = "SELECT * FROM call_queue WHERE status = 'waiting' ORDER BY timestamp ASC"
    with get_db_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
            cursor.execute(sql)
            return cursor.fetchall()

def simulate_incoming_call():
    """
    Simulates a new call coming into the system.
    It finds an agent, assigns the call, and updates all statuses.
    If no agent is available, the call is added to the queue.
    """
    print("\n--- INCOMING CALL ---")
    agent = get_next_available_agent()
    
    if agent:
       
        agent_id = agent['agent_id']
        agent_name = agent['name']
        
        print(f"Assigning call to Agent {agent_name} (ID: {agent_id}).")
        
       
        log_call(agent_id, 'assigned')
        
        
        set_agent_status(agent_id, 'on_call')
    else:
        print("All agents are busy. Adding call to queue.")
        queue_id = add_call_to_queue()
        print(f"Call added to queue (Queue ID: {queue_id}).")

def simulate_end_call(agent_id):
    """
    Simulates an agent finishing a call and becoming available.
    If there are calls in the queue, automatically assigns the next one to this agent.
    """
    print(f"\n--- Agent {agent_id} finished call. ---")
    set_agent_status(agent_id, 'available')
    
    # Check if there are calls waiting in the queue
    queued_call = get_next_queued_call()
    
    if queued_call:
        queue_id = queued_call['queue_id']
        print(f"Assigning queued call {queue_id} to agent {agent_id}.")
        assign_queued_call(queue_id, agent_id)
        set_agent_status(agent_id, 'on_call')
        print(f"Agent {agent_id} is now on a new call from the queue.")
    else:
        print(f"Agent {agent_id} is now available.")

def show_call_logs():
    """Helper function to display the call log."""
    print("\n--- Call Log Report ---")
    sql = "SELECT * FROM call_logs ORDER BY timestamp DESC LIMIT 10"
    
    with get_db_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
            cursor.execute(sql)
            logs = cursor.fetchall()
    
    if not logs:
        print("No calls logged yet.")
        return
        
    for log in logs:
        print(f"  [ID: {log['call_id']}] [Time: {log['timestamp']}] [Status: {log['call_status']}] [Agent ID: {log['assigned_agent_id']}]")



if __name__ == "__main__":
    
    
    setup_database()


    # Add 15 agents
    for i in range(1, 16):
        add_agent(f"agent {i}")
    
    # Set all agents to available
    for i in range(1, 16):
        set_agent_status(i, 'available')

     
    simulate_incoming_call()  
    simulate_incoming_call()  
    simulate_incoming_call()  
    
    
    simulate_incoming_call() 
    

    simulate_end_call(1) 
    simulate_end_call(3) 
    
    simulate_incoming_call() 
    simulate_incoming_call() 

    
    simulate_end_call(2) 
    
   
    simulate_end_call(1)
    simulate_end_call(3)
    
    
    simulate_incoming_call() 
    show_call_logs()