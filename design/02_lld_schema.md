# LLD — Database Schema (PostgreSQL)

See `diagrams/er_diagram.drawio`.

```sql
users
  id            UUID PK
  email         TEXT UNIQUE NOT NULL
  password_hash TEXT NOT NULL
  created_at    TIMESTAMPTZ DEFAULT now()

conversations
  id             UUID PK
  user_id        UUID FK -> users.id
  title          TEXT DEFAULT 'New Chat'
  system_prompt  TEXT DEFAULT NULL         -- NULL = default persona
  created_at     TIMESTAMPTZ DEFAULT now()
  updated_at     TIMESTAMPTZ DEFAULT now() -- sidebar sort key

messages
  id              UUID PK
  conversation_id UUID FK -> conversations.id
  role            TEXT CHECK (role IN ('user','assistant'))
  content         TEXT NOT NULL
  token_count     INT DEFAULT NULL
  is_active       BOOLEAN DEFAULT TRUE     -- regenerate = new row + old row flagged false
  created_at      TIMESTAMPTZ DEFAULT now()
```

**Indexes:** `conversations(user_id, updated_at DESC)`, `messages(conversation_id, created_at)`

**Migrations:** `create_all()` on backend startup for now (schema is stable). Upgrade to Alembic if/when schema changes post-launch.

**Regenerate model:** insert new assistant message, mark old `is_active = FALSE`. History queries always filter `is_active = TRUE`. Simplification of the "message tree with parent_id branching" real products use — noted as a future upgrade path, not implemented now.


/// Easy understanding 

Starting All the three dbs are empty : 
  Users : Empty
  Conversations : Empty
  messages : Empty

  Step 1 : Signup  
    1. Input <Post> 
      DB will change here : One row is inserted into "users" !!! 
      id : u1, email: bhavsi..., pwd _ hash : wkjdlj, created_at : time

    2. Create first conversation 
      1. Post 
        a. DB will change here : one row inserted into "conversation !!! 
        b. id : c1,  user_id : u1, title : Newchat, system_prompt : NULL, created_at : time, updated_at : time

        user_id : FK to the users.id

    3. Send first message in c1 
      1. Post : 
        DB change : 