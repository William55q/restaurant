-- 餐饮模拟系统数据库Schema
-- Restaurant Simulation System Database Schema

-- 菜品相关表
CREATE TABLE IF NOT EXISTS dishes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(100) NOT NULL,
    price DECIMAL(10,2) NOT NULL,
    profit_rate DECIMAL(5,2),
    avg_prep_time INTEGER,
    status VARCHAR(20) DEFAULT 'active',
    sales_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_dishes_status ON dishes(status);
CREATE INDEX IF NOT EXISTS idx_dishes_sales ON dishes(sales_count DESC);

CREATE TABLE IF NOT EXISTS dish_ingredients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dish_id INTEGER NOT NULL,
    ingredient_id INTEGER NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    unit VARCHAR(20),
    FOREIGN KEY (dish_id) REFERENCES dishes(id),
    FOREIGN KEY (ingredient_id) REFERENCES ingredients(id)
);

CREATE INDEX IF NOT EXISTS idx_dish_ingredients_dish ON dish_ingredients(dish_id);
CREATE INDEX IF NOT EXISTS idx_dish_ingredients_ingredient ON dish_ingredients(ingredient_id);

CREATE TABLE IF NOT EXISTS dish_processes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dish_id INTEGER NOT NULL,
    step_order INTEGER NOT NULL,
    process_type VARCHAR(20) NOT NULL,
    duration INTEGER NOT NULL,
    FOREIGN KEY (dish_id) REFERENCES dishes(id)
);

CREATE INDEX IF NOT EXISTS idx_dish_processes_dish ON dish_processes(dish_id);
CREATE INDEX IF NOT EXISTS idx_dish_processes_order ON dish_processes(dish_id, step_order);

-- 餐桌表
CREATE TABLE IF NOT EXISTS tables (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    table_number VARCHAR(20) NOT NULL UNIQUE,
    x_coordinate DECIMAL(10,2) NOT NULL,
    y_coordinate DECIMAL(10,2) NOT NULL,
    capacity INTEGER NOT NULL,
    is_private_room BOOLEAN DEFAULT FALSE,
    status VARCHAR(20) DEFAULT 'idle',
    current_guests INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_tables_status ON tables(status);
CREATE INDEX IF NOT EXISTS idx_tables_capacity ON tables(capacity);

-- 客人相关表
CREATE TABLE IF NOT EXISTS guests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(100),
    gender VARCHAR(10),
    personality_type VARCHAR(20),
    cuisine_preference VARCHAR(50),
    taste_preference VARCHAR(50),
    satisfaction INTEGER DEFAULT 100,
    arrival_time TIMESTAMP,
    departure_time TIMESTAMP,
    table_id INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (table_id) REFERENCES tables(id)
);

CREATE INDEX IF NOT EXISTS idx_guests_table ON guests(table_id);
CREATE INDEX IF NOT EXISTS idx_guests_arrival ON guests(arrival_time);
CREATE INDEX IF NOT EXISTS idx_guests_satisfaction ON guests(satisfaction);

CREATE TABLE IF NOT EXISTS guest_orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guest_id INTEGER NOT NULL,
    dish_id INTEGER NOT NULL,
    order_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    serve_time TIMESTAMP,
    wait_time INTEGER,
    status VARCHAR(20) DEFAULT 'pending',
    FOREIGN KEY (guest_id) REFERENCES guests(id),
    FOREIGN KEY (dish_id) REFERENCES dishes(id)
);

CREATE INDEX IF NOT EXISTS idx_guest_orders_guest ON guest_orders(guest_id);
CREATE INDEX IF NOT EXISTS idx_guest_orders_status ON guest_orders(status);
CREATE INDEX IF NOT EXISTS idx_guest_orders_time ON guest_orders(order_time);

CREATE TABLE IF NOT EXISTS complaints (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guest_id INTEGER NOT NULL,
    complaint_type VARCHAR(50),
    complaint_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    description TEXT,
    satisfaction_before INTEGER,
    satisfaction_after INTEGER,
    FOREIGN KEY (guest_id) REFERENCES guests(id)
);

CREATE INDEX IF NOT EXISTS idx_complaints_guest ON complaints(guest_id);
CREATE INDEX IF NOT EXISTS idx_complaints_time ON complaints(complaint_time);
CREATE INDEX IF NOT EXISTS idx_complaints_type ON complaints(complaint_type);

-- 服务员相关表
CREATE TABLE IF NOT EXISTS waiters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(100) NOT NULL,
    x_coordinate DECIMAL(10,2) DEFAULT 0,
    y_coordinate DECIMAL(10,2) DEFAULT 0,
    fatigue INTEGER DEFAULT 0,
    status VARCHAR(20) DEFAULT 'idle',
    current_task_id INTEGER,
    total_tasks_completed INTEGER DEFAULT 0,
    failed_tasks INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_waiters_status ON waiters(status);
CREATE INDEX IF NOT EXISTS idx_waiters_task ON waiters(current_task_id);

CREATE TABLE IF NOT EXISTS waiter_tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    waiter_id INTEGER NOT NULL,
    task_type VARCHAR(50) NOT NULL,
    priority INTEGER DEFAULT 1,
    target_table_id INTEGER,
    target_x DECIMAL(10,2),
    target_y DECIMAL(10,2),
    status VARCHAR(20) DEFAULT 'pending',
    created_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_time TIMESTAMP,
    estimated_duration INTEGER,
    FOREIGN KEY (waiter_id) REFERENCES waiters(id),
    FOREIGN KEY (target_table_id) REFERENCES tables(id)
);

CREATE INDEX IF NOT EXISTS idx_waiter_tasks_waiter ON waiter_tasks(waiter_id);
CREATE INDEX IF NOT EXISTS idx_waiter_tasks_status ON waiter_tasks(status);
CREATE INDEX IF NOT EXISTS idx_waiter_tasks_priority ON waiter_tasks(priority);

-- 厨师相关表
CREATE TABLE IF NOT EXISTS chefs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(100) NOT NULL,
    fatigue INTEGER DEFAULT 0,
    status VARCHAR(20) DEFAULT 'idle',
    current_task_id INTEGER,
    current_process_type VARCHAR(20),
    total_dishes_completed INTEGER DEFAULT 0,
    failed_dishes INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_chefs_status ON chefs(status);
CREATE INDEX IF NOT EXISTS idx_chefs_task ON chefs(current_task_id);

CREATE TABLE IF NOT EXISTS chef_tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chef_id INTEGER NOT NULL,
    order_id INTEGER NOT NULL,
    dish_id INTEGER NOT NULL,
    process_step INTEGER DEFAULT 1,
    process_type VARCHAR(20),
    status VARCHAR(20) DEFAULT 'pending',
    start_time TIMESTAMP,
    estimated_completion_time TIMESTAMP,
    FOREIGN KEY (chef_id) REFERENCES chefs(id),
    FOREIGN KEY (dish_id) REFERENCES dishes(id)
);

CREATE INDEX IF NOT EXISTS idx_chef_tasks_chef ON chef_tasks(chef_id);
CREATE INDEX IF NOT EXISTS idx_chef_tasks_status ON chef_tasks(status);
CREATE INDEX IF NOT EXISTS idx_chef_tasks_dish ON chef_tasks(dish_id);

-- 库存相关表
CREATE TABLE IF NOT EXISTS ingredients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(100) NOT NULL,
    stock DECIMAL(10,2) DEFAULT 0,
    unit VARCHAR(20),
    shelf_life INTEGER,
    restock_cycle INTEGER,
    last_restock_date TIMESTAMP,
    status VARCHAR(20) DEFAULT 'normal',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_ingredients_status ON ingredients(status);
CREATE INDEX IF NOT EXISTS idx_ingredients_name ON ingredients(name);

CREATE TABLE IF NOT EXISTS ingredient_purchases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ingredient_id INTEGER NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    cost DECIMAL(10,2) NOT NULL,
    purchase_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (ingredient_id) REFERENCES ingredients(id)
);

CREATE INDEX IF NOT EXISTS idx_purchases_ingredient ON ingredient_purchases(ingredient_id);
CREATE INDEX IF NOT EXISTS idx_purchases_date ON ingredient_purchases(purchase_date);

CREATE TABLE IF NOT EXISTS ingredient_usage (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ingredient_id INTEGER NOT NULL,
    dish_id INTEGER NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    usage_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (ingredient_id) REFERENCES ingredients(id),
    FOREIGN KEY (dish_id) REFERENCES dishes(id)
);

CREATE INDEX IF NOT EXISTS idx_usage_ingredient ON ingredient_usage(ingredient_id);
CREATE INDEX IF NOT EXISTS idx_usage_time ON ingredient_usage(usage_time);

-- 财务相关表
CREATE TABLE IF NOT EXISTS financial_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    record_type VARCHAR(20) NOT NULL,
    category VARCHAR(50),
    amount DECIMAL(10,2) NOT NULL,
    description TEXT,
    record_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    related_id INTEGER
);

CREATE INDEX IF NOT EXISTS idx_financial_type ON financial_records(record_type);
CREATE INDEX IF NOT EXISTS idx_financial_time ON financial_records(record_time);
CREATE INDEX IF NOT EXISTS idx_financial_category ON financial_records(category);

-- 客流相关表
CREATE TABLE IF NOT EXISTS traffic_patterns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    day_of_week INTEGER NOT NULL,
    time_slot INTEGER NOT NULL,
    guest_count INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(day_of_week, time_slot)
);

CREATE INDEX IF NOT EXISTS idx_traffic_day ON traffic_patterns(day_of_week);
CREATE INDEX IF NOT EXISTS idx_traffic_time ON traffic_patterns(time_slot);
