/*
 Navicat Premium Data Transfer

 Source Server         : 嘉定公安
 Source Server Type    : MySQL
 Source Server Version : 80044 (8.0.44-0ubuntu0.22.04.1)
 Source Host           : localhost:3306
 Source Schema         : jd_police

 Target Server Type    : MySQL
 Target Server Version : 80044 (8.0.44-0ubuntu0.22.04.1)
 File Encoding         : 65001

 Date: 22/12/2025 13:48:12
*/

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

-- ----------------------------
-- Table structure for department
-- ----------------------------
DROP TABLE IF EXISTS `department`;
CREATE TABLE `department`  (
  `id` int NOT NULL AUTO_INCREMENT COMMENT '主键id',
  `department_id` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '部门id',
  `parentid` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '父级id',
  `order` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '排序',
  `name` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '部门名字',
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL,
  `deleted_at` timestamp NULL DEFAULT NULL,
  PRIMARY KEY (`id`) USING BTREE
) ENGINE = InnoDB AUTO_INCREMENT = 6 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_general_ci COMMENT = '部门表' ROW_FORMAT = Dynamic;

-- ----------------------------
-- Records of department
-- ----------------------------
INSERT INTO `department` VALUES (1, '1', '0', '100000000', '汇嘉德信息科技', '2025-12-22 10:26:21', '2025-12-22 10:26:21', NULL);
INSERT INTO `department` VALUES (2, '2', '1', '100000000', '刑事侦查支队', '2025-12-22 10:26:21', '2025-12-22 10:26:21', NULL);
INSERT INTO `department` VALUES (3, '3', '2', '100000000', '刑事侦查1队', '2025-12-22 10:26:21', '2025-12-22 10:26:21', NULL);
INSERT INTO `department` VALUES (4, '4', '2', '99999000', '刑事侦查2队', '2025-12-22 10:26:21', '2025-12-22 10:26:21', NULL);
INSERT INTO `department` VALUES (5, '5', '1', '99999000', '其他（待设置部门）', '2025-12-22 10:26:21', '2025-12-22 10:26:21', NULL);

-- ----------------------------
-- Table structure for failed_jobs
-- ----------------------------
DROP TABLE IF EXISTS `failed_jobs`;
CREATE TABLE `failed_jobs`  (
  `id` bigint UNSIGNED NOT NULL AUTO_INCREMENT,
  `uuid` varchar(191) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL,
  `connection` text CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL,
  `queue` text CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL,
  `payload` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL,
  `exception` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL,
  `failed_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE INDEX `failed_jobs_uuid_unique`(`uuid` ASC) USING BTREE
) ENGINE = InnoDB AUTO_INCREMENT = 870 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_unicode_ci ROW_FORMAT = Dynamic;

-- ----------------------------
-- Records of failed_jobs
-- ----------------------------

-- ----------------------------
-- Table structure for hui_hua
-- ----------------------------
DROP TABLE IF EXISTS `hui_hua`;
CREATE TABLE `hui_hua`  (
  `msgid` varchar(64) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '消息唯一ID，企业微信生成，全局唯一',
  `sender_type` tinyint NOT NULL COMMENT '发送者类型：1=员工，2=外部联系人，3=机器人',
  `sender_id` varchar(64) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '发送者的企业微信ID',
  `send_time` int NOT NULL COMMENT '消息发送时间戳（Unix 时间，单位：秒）',
  `send_datetime` datetime GENERATED ALWAYS AS (from_unixtime(`send_time`)) STORED COMMENT '消息发送时间（自动从 send_time 转换）' NULL,
  `msgtype` tinyint NOT NULL COMMENT '消息类型：1=文本，2=图片，3=表情',
  `encrypted_secret_key` text CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '加密的会话密钥（用于解密消息内容）',
  `decrypted_secret_key` text CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '解密的会话密钥（用于解密消息内容）',
  `public_key_ver` int NOT NULL DEFAULT 1 COMMENT '加密所使用的公钥版本号，默认为1',
  `chatid` varchar(64) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT '群聊ID，私聊消息此字段为空',
  `one_chat_key` varchar(128) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL,
  PRIMARY KEY (`msgid`) USING BTREE,
  INDEX `idx_send_time`(`send_time` ASC) USING BTREE COMMENT '按时间戳排序查询优化',
  INDEX `idx_sender_id`(`sender_id` ASC) USING BTREE COMMENT '按发送者ID查询优化',
  INDEX `idx_chatid`(`chatid` ASC) USING BTREE COMMENT '按群聊ID查询优化',
  INDEX `idx_send_datetime`(`send_datetime` ASC) USING BTREE COMMENT '按日期时间范围查询优化'
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '企业微信会话记录主表：存储每条消息的核心元数据' ROW_FORMAT = Dynamic;

-- ----------------------------
-- Records of hui_hua
-- ----------------------------
INSERT INTO `hui_hua` VALUES ('mAP9oiegeSx-DfQ8kEvmV0GhFp2pvmKHEB3IFZFw4ESGI', 1, '13918421252', 1766379950, DEFAULT, 1, 'MvzsMmoMPqyiRSbAjVQJSLkLtQFFyQj8qwcFhfexhUBJfKSsCyqHFNULDItOZp2nMmXYmshwXuX4RZ4I/E4OYK2gL6CBMrjyaQKcF+p4F0oUagiHmS5eucWK+SEI8U8WwswN++sDC1K/KFfk9iDkK+uNym6Axr04d+PoKwvGBgd/3wThhrmHJtD/3bEt8Fu1n6ohXB2qIQ0LrnahSFGvbPS0ml4uH/xHI/nes/i+sJeR67bUaxTN8WeG7jD2W4mWYnXkC8WEdTxk9FMJMI+lZORhj7jtgPPfNM7XVWCIcw/MmFlObSgXguSDFSWWQGKqky86+LHpu7jhOB7JYjWyBQ==', 'CAEQARpAfKvyy4GqfDfkl3Wz5MDEmxnifF1bmwo8H4FGduKikIB+amQgDYYDXV6M0NfTlVhDO/2D1PmyGDi7E104hF3zYyDc3Jy4Dw==', 2, '', 'wmz1L9IgAAItCrP7p1LP0XlHviTjl63A|13918421252');
INSERT INTO `hui_hua` VALUES ('mAP9oiegeSx-DfQ8kEvmV0GhzCeYWg_KnrdOkHrfeJmrT', 1, '13918421252', 1766379976, DEFAULT, 1, 'N8OJYxVRM6o4mtU7O53MofdUhwcgek5Arkco4/nCzPp/MaCFMlQBKzAHkNN//QGPCNwnc82qyW9ifRdA2gLq+KIRo6oZ/apF6JzIDKv04VHKfCzYgljo1RXCEMTJ4WAuiXpty+30PZjRCXQVt45Yr93Ebj2PtlwMc+6aX7mR0CFBB3593HmTXyI1aHoZIVpBji970nh4KQL1IOahdmZkVJp/bTSXOUTCqE0kQ7oIWvMv/YusDPCde/EseU4V9UxgtSaCaI5mHBiaOXycwZVhAgAhg8BGcFZDBFbIwPIIfZ0K9tohZu2sdc65YoZNh8aOaRJ64NWEsb3d/sVJJUUiyw==', 'CAEQARpATUQUtr5DYw3aUG8UXY24I90BXJFejILxnimXvnL/6J6SwY8WXRwWbI4zfdVmK2W7z1h9K5bhcSnycMqusCgOLSDBxfT0Dw==', 2, '', 'wmz1L9IgAAItCrP7p1LP0XlHviTjl63A|13918421252');
INSERT INTO `hui_hua` VALUES ('mAP9oiegeSx-DfQ8kEvmV0Gj4tFcuGioB_pRGfi7ekFe8', 1, '13918421252', 1766379895, DEFAULT, 1, 'dT0rJhCkOm8Y38dMO6rde9p1SEXQqFaFl4UemX0wGxjYuEfliS/NdeUx1bMEQWDyZkBGYYiW3Gvg48EMZm9W70CABEWNhJrDz1yQHoTQ3w7ya7AEAM9l8CQmWFVS01M1ZDfFdMx/RzTUoMiLp4peQ+n7g5v/KimtpSsimPC5IqS3THgxymKPYjQuczaCIkV9YmLkL9J0I8X2lviZi/cA0zUo7nE1K/55q1vQLXFQYOhfwV8PkJudeyFA9m4AZPe/cGDDSPPG/hDxeY7wnk5zCpkHsQp3tbbJ7edXioOFlTev7fmnY0DIfCd0vdCmrx7rmwBYwFMcl1AeOwjcGwweBg==', 'CAEQARpAqqkGStdPgzdxC92SdypHRlC9+akRJc6Nu4WwUCeSiFs0whQAJfDq65gxSbq477wcmNOEGfSXrwuv0qjAt3o29yCTxv27AQ==', 2, '', 'wmz1L9IgAAItCrP7p1LP0XlHviTjl63A|13918421252');
INSERT INTO `hui_hua` VALUES ('mAP9oiegeSx-DfQ8kEvmV0GjEc_tt_pNtWpj2_XeDUuZn', 1, '13918421252', 1766382335, DEFAULT, 1, 'BTjrJM3el5ayt5BJD7gsp1hWJLznYuWHbEdWIW7ffikVRGixRPW5p+8KWGg+ckBrRYUCHdul9Q4cVyzWf6HZuqHmyy3hicBwVUQ8wrKczTXL/k0n1Bqjgw1VPAbzTjH5wly84RAp4jobfSfumOYa+vGykwh4LmpSeyN4Gf4cvUTBG3HuRtrDCyMzcRRwfSWobUzo6aqSGwsjtz/feZdVAjA/K6cKHOX1J3ZCWy2T4WSke7lmLo7vXL79aNVv745meyZ9NQm1zMfLMIUP56yyNqodMIMWLg/G8rpKn8rc415YEtCIK/jfDiIuhrhib7g+YR/YPjBp8Stl4W4OeXV/Rg==', 'CAEQARpAYeQV+wNhgWnbH9St9uAuU5Ef393D0fjJjVc2XUfuOSRxqIEZtlS0jDUzVpocxIiY2s15qv8yM73+i38UXEXzniC2i6nsDg==', 2, '', 'wmz1L9IgAAItCrP7p1LP0XlHviTjl63A|13918421252');

-- ----------------------------
-- Table structure for hui_hua_cursor
-- ----------------------------
DROP TABLE IF EXISTS `hui_hua_cursor`;
CREATE TABLE `hui_hua_cursor`  (
  `id` int UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `cursor` varchar(255) CHARACTER SET utf8mb3 COLLATE utf8mb3_general_ci NULL DEFAULT NULL COMMENT '会话拉取游标',
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL,
  `deleted_at` timestamp NULL DEFAULT NULL,
  `type` varchar(255) CHARACTER SET utf8mb3 COLLATE utf8mb3_general_ci NULL DEFAULT NULL,
  PRIMARY KEY (`id`) USING BTREE
) ENGINE = InnoDB AUTO_INCREMENT = 7 CHARACTER SET = utf8mb3 COLLATE = utf8mb3_general_ci COMMENT = '会话拉取游标' ROW_FORMAT = Dynamic;

-- ----------------------------
-- Records of hui_hua_cursor
-- ----------------------------
INSERT INTO `hui_hua_cursor` VALUES (3, 'nc#BnvjDmKSuoX3dLKG2ccQrNiUyp2zBYYu5HqCckroDgCpggcp4n3ZmZDePaFKnk9j', '2025-11-21 10:06:02', '2025-12-22 13:45:56', NULL, 'hui_hua');
INSERT INTO `hui_hua_cursor` VALUES (5, 'nc#BnvjDmKSuoX3dLKG2ccQrNiUyp2zBYYu5HqCckroDgATCBeW_4tf1OeDL-8XC5i1', '2025-12-18 16:06:03', '2025-12-18 16:07:58', '2025-12-18 16:07:58', 'hui_hua_hit');
INSERT INTO `hui_hua_cursor` VALUES (6, 'nc#BnvjDmKSuoX3dLKG2ccQrNiUyp2zBYYu5HqCckroDgAkPsenaO4nhzviUMWgMc36', '2025-12-18 16:08:05', '2025-12-22 13:46:05', NULL, 'hui_hua_hit');

-- ----------------------------
-- Table structure for hui_hua_group
-- ----------------------------
DROP TABLE IF EXISTS `hui_hua_group`;
CREATE TABLE `hui_hua_group`  (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `chatid` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '群ID',
  `chart_name` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT '群名称，内部群（为空），外部群（可以获取到群名）',
  `room_create_time` varchar(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '群创建时间（时间戳）',
  `room_create_time_convert` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL,
  `chart_json` varchar(5000) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT '群JSON信息',
  `creator` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '群创建人',
  `type` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT '1:内部群，2:外部群',
  `create_time` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT '创建时间（年月日格式）',
  `update_time` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT '更新时间（年月日格式）',
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE INDEX `chatid`(`chatid` ASC) USING BTREE,
  INDEX `idx_chatid`(`chatid` ASC) USING BTREE,
  INDEX `idx_creator`(`creator` ASC) USING BTREE,
  INDEX `idx_room_create_time`(`room_create_time` ASC) USING BTREE
) ENGINE = InnoDB AUTO_INCREMENT = 20 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '绘画群组表' ROW_FORMAT = Dynamic;

-- ----------------------------
-- Records of hui_hua_group
-- ----------------------------
INSERT INTO `hui_hua_group` VALUES (8, 'wrveHUQwAAuS0S1aSQJZsEpsjMNGHJvQ', '', '1724378270', '2024-08-23 09:57:50', NULL, 'XueQingYun', '1', '2025-09-29 11:25:18', '2025-09-29 11:25:18');
INSERT INTO `hui_hua_group` VALUES (9, 'wrveHUQwAAm3CPftSXgojewLnkq42mIg', '测试会话群', '1758779488', '2025-09-25 13:51:28', NULL, 'GuoZhiWei', '2', '2025-09-29 11:25:19', '2025-09-29 11:25:19');
INSERT INTO `hui_hua_group` VALUES (10, 'wrveHUQwAA2enBttauu_zPr6z4zUgzoA', '', '1758853152', '2025-09-26 10:19:12', NULL, 'GuoZhiWei', '1', '2025-09-29 11:25:19', '2025-09-29 11:25:19');
INSERT INTO `hui_hua_group` VALUES (11, 'wrveHUQwAA2OuhGAomrdlz0YnocYC2MQ', '外部群测试-临枢', '1759222912', '2025-09-30 17:01:52', NULL, '13013671051', '2', '2025-10-17 17:41:26', '2025-10-17 17:41:26');
INSERT INTO `hui_hua_group` VALUES (12, 'wrveHUQwAAlzQudeuqdY03Noo2oj1Nzw', '', '1760580984', '2025-10-16 10:16:24', NULL, '13013671051', '1', '2025-10-17 17:41:28', '2025-10-17 17:41:28');
INSERT INTO `hui_hua_group` VALUES (13, 'wrveHUQwAABs3tAJPfoLZdXE8KjmJGTw', '', '1758186606', '2025-09-18 17:10:06', NULL, 'ZhouZhengKai', '2', '2025-10-17 17:41:29', '2025-10-17 17:41:29');
INSERT INTO `hui_hua_group` VALUES (14, 'wrveHUQwAA113KARRY06nPjhWhbrzylw', '', '1760595688', '2025-10-16 14:21:28', NULL, 'GuoZhiWei', '2', '2025-10-21 16:14:11', '2025-10-21 16:14:11');
INSERT INTO `hui_hua_group` VALUES (15, 'wrz1L9IgAAZR2Rczqp4qR_jnkq8Gbqkw', '测试小群', '1762320616', '2025-11-05 13:30:16', NULL, '13918421252', '2', '2025-11-13 15:45:18', '2025-11-24 14:53:26');
INSERT INTO `hui_hua_group` VALUES (16, 'wrz1L9IgAAo_eBYGKcENttxfEOk4xIig', '', '1751857148', '2025-07-07 10:59:08', NULL, 'XueQingYun', '1', '2025-11-14 15:47:03', '2025-11-14 15:47:03');
INSERT INTO `hui_hua_group` VALUES (17, 'wrz1L9IgAAvAXJB6r6nzKTqGufGs03KA', '测试2群', '1763519965', '2025-11-19 10:39:25', NULL, '13918421252', '2', '2025-11-19 15:11:03', '2025-11-22 10:10:21');
INSERT INTO `hui_hua_group` VALUES (18, 'wrz1L9IgAAjKTjhnr6jOiWA4PVQxC9DQ', '测试三群2', '1763949109', '2025-11-24 09:51:49', NULL, '13918421252', '2', '2025-11-24 09:51:51', '2025-11-24 14:53:20');
INSERT INTO `hui_hua_group` VALUES (19, 'wrz1L9IgAA8jwpHF1cflBnAdE070PxjQ', '', '1763949891', '2025-11-24 10:04:51', NULL, '13918421252', '1', '2025-11-24 10:06:05', '2025-11-24 10:06:05');

-- ----------------------------
-- Table structure for hui_hua_hit
-- ----------------------------
DROP TABLE IF EXISTS `hui_hua_hit`;
CREATE TABLE `hui_hua_hit`  (
  `id` bigint UNSIGNED NOT NULL AUTO_INCREMENT,
  `msgid` varchar(64) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '消息唯一ID，企业微信生成，全局唯一',
  `department_id` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '部门id',
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL,
  `chatid` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '部门id',
  `send_status` tinyint NULL DEFAULT NULL,
  `send_time` int NOT NULL COMMENT '冗余消息发送时间戳，来自hui_hua表',
  `status` tinyint NULL DEFAULT NULL,
  `hit_rule_list` json NULL,
  `sender_type` tinyint NULL DEFAULT NULL COMMENT '发送者类型：1=员工，2=外部联系人，3=机器人',
  PRIMARY KEY (`id`) USING BTREE,
  INDEX `idx_send_time`(`send_time` ASC) USING BTREE,
  INDEX `risk_alerts_msgid_unique`(`msgid` ASC) USING BTREE
) ENGINE = InnoDB AUTO_INCREMENT = 5 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '风险预警表' ROW_FORMAT = Dynamic;

-- ----------------------------
-- Records of hui_hua_hit
-- ----------------------------
INSERT INTO `hui_hua_hit` VALUES (1, 'mAP9oiegeSx-DfQ8kEvmV0Gj4tFcuGioB_pRGfi7ekFe8', '3', '2025-12-22 13:05:05', '2025-12-22 13:05:05', '', 0, 1766379895, 0, '[{\"rule_id\": \"nr#ppLLhT-OKn85cZucxVMNa0G9p7EGFKMSj8NubhuHjyg\", \"semantics_list\": [], \"has_hit_keyword\": true}]', 1);
INSERT INTO `hui_hua_hit` VALUES (2, 'mAP9oiegeSx-DfQ8kEvmV0GhFp2pvmKHEB3IFZFw4ESGI', '3', '2025-12-22 13:06:03', '2025-12-22 13:06:03', '', 0, 1766379950, 0, '[{\"rule_id\": \"nr#ppLLhT-OKn85cZucxVMNa4uE1gVOZ67tfXk55U3sCN4\", \"semantics_list\": [2], \"has_hit_keyword\": false}, {\"rule_id\": \"nr#ppLLhT-OKn85cZucxVMNa6-36x4ukBJnew1Amm5FaZw\", \"semantics_list\": [2], \"has_hit_keyword\": false}]', 1);
INSERT INTO `hui_hua_hit` VALUES (3, 'mAP9oiegeSx-DfQ8kEvmV0GhzCeYWg_KnrdOkHrfeJmrT', '3', '2025-12-22 13:07:04', '2025-12-22 13:44:50', '', 1, 1766379976, 1, '[{\"rule_id\": \"nr#ppLLhT-OKn85cZucxVMNa4uE1gVOZ67tfXk55U3sCN4\", \"semantics_list\": [3], \"has_hit_keyword\": false}, {\"rule_id\": \"nr#ppLLhT-OKn85cZucxVMNa6-36x4ukBJnew1Amm5FaZw\", \"semantics_list\": [], \"has_hit_keyword\": true}]', 1);
INSERT INTO `hui_hua_hit` VALUES (4, 'mAP9oiegeSx-DfQ8kEvmV0GjEc_tt_pNtWpj2_XeDUuZn', '3', '2025-12-22 13:46:05', '2025-12-22 13:47:07', '', 0, 1766382335, 2, '[{\"rule_id\": \"nr#ppLLhT-OKn85cZucxVMNa4uE1gVOZ67tfXk55U3sCN4\", \"semantics_list\": [2], \"has_hit_keyword\": false}, {\"rule_id\": \"nr#ppLLhT-OKn85cZucxVMNa6-36x4ukBJnew1Amm5FaZw\", \"semantics_list\": [2], \"has_hit_keyword\": false}]', 1);

-- ----------------------------
-- Table structure for hui_hua_hit_review
-- ----------------------------
DROP TABLE IF EXISTS `hui_hua_hit_review`;
CREATE TABLE `hui_hua_hit_review`  (
  `id` bigint UNSIGNED NOT NULL AUTO_INCREMENT,
  `risk_id` bigint UNSIGNED NOT NULL COMMENT '风险预警ID',
  `msgid` varchar(64) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '消息唯一ID',
  `chatid` varchar(64) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '' COMMENT '群聊id',
  `distribute_userid` varchar(64) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '下发者ID',
  `distribute_time` datetime NOT NULL COMMENT '下发时间',
  `distribute_note` varchar(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '下发备注',
  `audit_userid` varchar(64) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '' COMMENT '审核ID',
  `audit_time` datetime NULL DEFAULT NULL COMMENT '审核时间',
  `audit_note` varchar(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '' COMMENT '审核备注',
  `report_userid` varchar(64) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '' COMMENT '上报者userid',
  `report_time` datetime NULL DEFAULT NULL COMMENT '上报时间',
  `report_note` varchar(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '' COMMENT '上报备注',
  `status` tinyint(1) NOT NULL DEFAULT 0 COMMENT '状态：0-待处理，1-正常处理，2-已取消，3-误报',
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL,
  `state` tinyint(1) NULL DEFAULT 0,
  `report_status` tinyint(1) NULL DEFAULT 0 COMMENT '0 默认 1 审核中  2 审核完成',
  PRIMARY KEY (`id`) USING BTREE,
  INDEX `idx_risk_id`(`risk_id` ASC) USING BTREE,
  INDEX `idx_msgid`(`msgid` ASC) USING BTREE
) ENGINE = InnoDB AUTO_INCREMENT = 3 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '风险预警审核记录表' ROW_FORMAT = Dynamic;

-- ----------------------------
-- Records of hui_hua_hit_review
-- ----------------------------
INSERT INTO `hui_hua_hit_review` VALUES (1, 3, 'mAP9oiegeSx-DfQ8kEvmV0GhzCeYWg_KnrdOkHrfeJmrT', '', 'DongDong', '2025-12-22 13:44:50', '', '', NULL, '', '', NULL, '', 0, '2025-12-22 13:44:50', '2025-12-22 13:44:50', 0, 0);
INSERT INTO `hui_hua_hit_review` VALUES (2, 4, 'mAP9oiegeSx-DfQ8kEvmV0GjEc_tt_pNtWpj2_XeDUuZn', '', 'DongDong', '2025-12-22 13:47:07', '移除误报', '', NULL, '', '', NULL, '', 3, '2025-12-22 13:47:07', '2025-12-22 13:47:07', 2, 0);

-- ----------------------------
-- Table structure for hui_hua_hit_review_receiver
-- ----------------------------
DROP TABLE IF EXISTS `hui_hua_hit_review_receiver`;
CREATE TABLE `hui_hua_hit_review_receiver`  (
  `review_id` bigint UNSIGNED NOT NULL COMMENT '审核记录ID',
  `msgid` varchar(64) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '消息唯一ID',
  `chatid` varchar(64) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '' COMMENT '群聊id',
  `receiver_userid` varchar(64) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '接收者ID',
  INDEX `idx_receiver_userid`(`receiver_userid` ASC) USING BTREE,
  INDEX `idx_review_id`(`review_id` ASC) USING BTREE
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '风险预警审核接收者表' ROW_FORMAT = Dynamic;

-- ----------------------------
-- Records of hui_hua_hit_review_receiver
-- ----------------------------
INSERT INTO `hui_hua_hit_review_receiver` VALUES (1, 'mAP9oiegeSx-DfQ8kEvmV0GhzCeYWg_KnrdOkHrfeJmrT', '', 'LuoWang');
