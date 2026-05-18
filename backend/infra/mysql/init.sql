-- 灵犀智守 (AIT_KEEPER) 数据库初始化脚本
-- 适用数据库: MySQL 8.0+

CREATE DATABASE IF NOT EXISTS `ait_keeper` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE `ait_keeper`;

-- 1. 用户表
CREATE TABLE IF NOT EXISTS `users` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `username` VARCHAR(50) NOT NULL UNIQUE COMMENT '用户名',
    `email` VARCHAR(100) NOT NULL UNIQUE COMMENT '邮箱',
    `password_hash` VARCHAR(255) NOT NULL COMMENT '哈希密码',
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    `last_login` DATETIME NULL,
    `status` VARCHAR(20) DEFAULT 'active' COMMENT '状态: active/disabled'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. 会话记录表
CREATE TABLE IF NOT EXISTS `conversations` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT NOT NULL,
    `title` VARCHAR(255) NOT NULL DEFAULT '新对话',
    `status` VARCHAR(20) DEFAULT 'ongoing' COMMENT '会话状态',
    `dialogue_type` ENUM('NORMAL', 'DEEP_THINKING', 'WEB_SEARCH', 'RAG') NOT NULL DEFAULT 'NORMAL',
    `scene` VARCHAR(50) DEFAULT 'general' COMMENT '对话场景',
    `is_deleted` BOOLEAN DEFAULT FALSE,
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (`user_id`) REFERENCES `users`(`id`) ON DELETE CASCADE,
    INDEX `idx_user_scene` (`user_id`, `scene`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. 消息记录明细表
CREATE TABLE IF NOT EXISTS `messages` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `conversation_id` INT NOT NULL,
    `sender` VARCHAR(50) NOT NULL COMMENT '发送者: user/assistant',
    `content` TEXT NOT NULL COMMENT '消息内容',
    `message_type` VARCHAR(20) DEFAULT 'text' COMMENT '消息类型: text/image/card',
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (`conversation_id`) REFERENCES `conversations`(`id`) ON DELETE CASCADE,
    INDEX `idx_conv_id` (`conversation_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. 知识库文档元数据表
CREATE TABLE IF NOT EXISTS `documents` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT NOT NULL COMMENT '上传者ID',
    `filename` VARCHAR(255) NOT NULL COMMENT '存储文件名',
    `original_name` VARCHAR(255) NOT NULL COMMENT '原始文件名',
    `file_type` ENUM('pdf', 'excel', 'markdown', 'text', 'word', 'other') DEFAULT 'other' COMMENT '文件类型',
    `file_size` BIGINT DEFAULT 0 COMMENT '文件大小(bytes)',
    `status` ENUM('uploading', 'processing', 'completed', 'failed') DEFAULT 'uploading' COMMENT '解析状态',
    `task_id` VARCHAR(128) DEFAULT NULL COMMENT '关联后台任务ID',
    `category` VARCHAR(50) DEFAULT 'general' COMMENT '场景分类',
    `error_msg` VARCHAR(512) DEFAULT NULL COMMENT '失败原因',
    `chunk_count` INT DEFAULT 0 COMMENT '文档切块数量',
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX `idx_user_category` (`user_id`, `category`),
    INDEX `idx_task_id` (`task_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. 业务场景配置表 (实现场景动态管理)
CREATE TABLE IF NOT EXISTS `scenes` (
    `id` VARCHAR(50) PRIMARY KEY COMMENT '场景ID (如 ecommerce, code)',
    `name` VARCHAR(100) NOT NULL COMMENT '场景名称',
    `icon` VARCHAR(50) DEFAULT '🤖' COMMENT '显示图标',
    `description` VARCHAR(512) DEFAULT NULL COMMENT '描述',
    `config_json` TEXT COMMENT '场景特有配置 (JSON格式)',
    `is_active` BOOLEAN DEFAULT TRUE COMMENT '是否启用',
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. AI 技能/工具定义表
CREATE TABLE IF NOT EXISTS `skills` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `name` VARCHAR(100) NOT NULL UNIQUE COMMENT '技能标识',
    `display_name` VARCHAR(100) COMMENT '显示名称',
    `type` ENUM('mcp', 'local', 'plugin') DEFAULT 'local' COMMENT '技能类型',
    `endpoint` VARCHAR(255) DEFAULT NULL COMMENT '如果是MCP，记录连接地址',
    `description` TEXT COMMENT '功能说明',
    `is_enabled` BOOLEAN DEFAULT TRUE,
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 7. 全局系统配置表
CREATE TABLE IF NOT EXISTS `system_configs` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `config_key` VARCHAR(100) NOT NULL UNIQUE COMMENT '配置项键名',
    `config_value` TEXT COMMENT '配置项内容',
    `config_group` VARCHAR(50) DEFAULT 'general' COMMENT '配置分组',
    `remark` VARCHAR(255) DEFAULT NULL COMMENT '备注说明'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 8. 审计与操作日志表
CREATE TABLE IF NOT EXISTS `audit_logs` (
    `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT DEFAULT NULL,
    `action` VARCHAR(100) NOT NULL COMMENT '操作动作',
    `target_type` VARCHAR(50) COMMENT '操作对象类型',
    `target_id` VARCHAR(100) COMMENT '操作对象ID',
    `details` TEXT COMMENT '详细信息',
    `ip_address` VARCHAR(45) DEFAULT NULL,
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX `idx_user_action` (`user_id`, `action`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 预置一些基础数据
INSERT IGNORE INTO `scenes` (`id`, `name`, `icon`, `description`, `config_json`) VALUES 
('general', '通用助手', '🌍', '全能型AI助手，适用于日常咨询', '{"is_ecommerce_logic": false}'),
('ecommerce', '电商客服', '🛒', '专注商品咨询、物流查询及售后处理', '{"is_ecommerce_logic": true, "import_config": {"chunk_size": 1500, "chunk_overlap": 150}}'),
('code', '代码专家', '💻', '深谙各类编程语言，助力开发工作', '{"is_ecommerce_logic": false}'),
('sales', '销售助手', '💼', '提供专业营销建议及话术支持', '{"is_ecommerce_logic": false}');
