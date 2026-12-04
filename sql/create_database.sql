-- Создание базы данных и пользователя приложения.
-- Выполняется от имени root один раз при первичной настройке.

CREATE DATABASE IF NOT EXISTS recipe_manager
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'recipe_app'@'localhost'
    IDENTIFIED BY 'Recipe_App_2026!';

ALTER USER 'recipe_app'@'localhost'
    IDENTIFIED BY 'Recipe_App_2026!';

GRANT ALL PRIVILEGES ON recipe_manager.* TO 'recipe_app'@'localhost';

FLUSH PRIVILEGES;
