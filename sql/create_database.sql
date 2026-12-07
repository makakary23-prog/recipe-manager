-- Выполняется один раз от имени root (в MySQL Workbench или в консоли mysql).
CREATE DATABASE IF NOT EXISTS recipe_manager
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'recipe_app'@'localhost' IDENTIFIED BY 'Recipe_App_2026!';
CREATE USER IF NOT EXISTS 'recipe_app'@'127.0.0.1' IDENTIFIED BY 'Recipe_App_2026!';

GRANT ALL PRIVILEGES ON recipe_manager.* TO 'recipe_app'@'localhost';
GRANT ALL PRIVILEGES ON recipe_manager.* TO 'recipe_app'@'127.0.0.1';
FLUSH PRIVILEGES;
