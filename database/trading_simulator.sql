-- MySQL dump 10.13  Distrib 8.0.45, for Win64 (x86_64)
--
-- Host: localhost    Database: trading_simulator
-- ------------------------------------------------------
-- Server version	8.0.45

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `accounts`
--

DROP TABLE IF EXISTS `accounts`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `accounts` (
  `account_id` int unsigned NOT NULL AUTO_INCREMENT COMMENT 'Account ID',
  `user_id` int unsigned NOT NULL COMMENT 'User ID',
  `balance` decimal(20,8) NOT NULL DEFAULT '0.00000000' COMMENT 'Available Balance',
  `currency` varchar(10) NOT NULL DEFAULT 'USD' COMMENT 'Currency',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Created Time',
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Updated Time',
  PRIMARY KEY (`account_id`),
  UNIQUE KEY `uk_user_id` (`user_id`),
  CONSTRAINT `fk_accounts_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`user_id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=15 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Account Fund Table';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `accounts`
--

LOCK TABLES `accounts` WRITE;
/*!40000 ALTER TABLE `accounts` DISABLE KEYS */;
INSERT INTO `accounts` VALUES (1,1,1000000.00000000,'USD','2026-04-23 00:57:08','2026-04-23 19:06:50'),(2,2,10000.00000000,'USD','2026-04-23 12:42:14','2026-04-23 12:42:14');
/*!40000 ALTER TABLE `accounts` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `admin_logs`
--

DROP TABLE IF EXISTS `admin_logs`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `admin_logs` (
  `log_id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `admin_id` int unsigned NOT NULL,
  `action` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `target_type` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `target_id` int unsigned DEFAULT NULL,
  `details` text COLLATE utf8mb4_unicode_ci,
  `created_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`log_id`),
  KEY `admin_id` (`admin_id`),
  CONSTRAINT `admin_logs_ibfk_1` FOREIGN KEY (`admin_id`) REFERENCES `users` (`user_id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `admin_logs`
--

LOCK TABLES `admin_logs` WRITE;
/*!40000 ALTER TABLE `admin_logs` DISABLE KEYS */;
INSERT INTO `admin_logs` VALUES (1,2,'UPDATE_SYMBOL','SYMBOL',1,'Updated symbol BTCUSD','2026-05-17 18:09:22');
/*!40000 ALTER TABLE `admin_logs` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `data_feeds`
--

DROP TABLE IF EXISTS `data_feeds`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `data_feeds` (
  `feed_id` int unsigned NOT NULL AUTO_INCREMENT COMMENT 'Feed ID',
  `symbol_id` int unsigned NOT NULL COMMENT 'Symbol ID',
  `name` varchar(100) NOT NULL COMMENT 'Feed Name',
  `url` varchar(500) NOT NULL COMMENT 'API URL',
  `json_path` varchar(255) NOT NULL COMMENT 'JSON path to price (e.g., data.price)',
  `fetch_interval` int unsigned NOT NULL DEFAULT '60' COMMENT 'Fetch interval in seconds',
  `last_fetch_at` datetime DEFAULT NULL COMMENT 'Last fetch time',
  `last_fetch_status` varchar(10) DEFAULT NULL COMMENT 'success or error',
  `last_fetch_message` varchar(255) DEFAULT NULL COMMENT 'Last fetch detail',
  `is_active` tinyint(1) NOT NULL DEFAULT '1' COMMENT 'Active status',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Created Time',
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Updated Time',
  PRIMARY KEY (`feed_id`),
  KEY `idx_symbol_id` (`symbol_id`),
  CONSTRAINT `fk_data_feeds_symbol` FOREIGN KEY (`symbol_id`) REFERENCES `symbols` (`symbol_id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=10 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Data Feed Configuration';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `data_feeds`
--

LOCK TABLES `data_feeds` WRITE;
/*!40000 ALTER TABLE `data_feeds` DISABLE KEYS */;
INSERT INTO `data_feeds` VALUES (1,1,'CoinGecko BTC USD','https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd','bitcoin.usd',120,'2026-05-19 09:22:51','error','',1,'2026-05-19 16:23:46','2026-05-19 17:22:51'),(2,6,'CoinGecko USDT','https://api.coingecko.com/api/v3/simple/price?ids=tether&vs_currencies=usd','tether.usd',60,'2026-05-19 09:23:01','error','',1,'2026-05-19 16:39:33','2026-05-19 17:23:01'),(3,2,'CoinGecko ETH','https://api.coingecko.com/api/v3/simple/price?ids=ethereum&vs_currencies=usd','ethereum.usd',60,'2026-05-19 09:22:52','error','',1,'2026-05-19 17:00:31','2026-05-19 17:22:52'),(4,3,'Finnhub AAPL','https://finnhub.io/api/v1/quote?symbol=AAPL&token=d862hl1r01qmuqqc9g20d862hl1r01qmuqqc9g2g','c',60,'2026-05-19 09:22:31','error','',1,'2026-05-19 17:04:17','2026-05-19 17:22:31'),(5,4,'Finnhub GOOGL','https://finnhub.io/api/v1/quote?symbol=GOOGL&token=d862hl1r01qmuqqc9g20d862hl1r01qmuqqc9g2g','c',60,'2026-05-19 09:23:02','error','',1,'2026-05-19 17:12:43','2026-05-19 17:23:02'),(6,5,'Finnhub TSLA','https://finnhub.io/api/v1/quote?symbol=TSLA&token=d862hl1r01qmuqqc9g20d862hl1r01qmuqqc9g2g','c',60,'2026-05-19 09:22:41','error','',1,'2026-05-19 17:14:05','2026-05-19 17:22:41'),(7,7,'Finnhub GOLD (GLD)','https://finnhub.io/api/v1/quote?symbol=GLD&token=d862hl1r01qmuqqc9g20d862hl1r01qmuqqc9g2g','c',60,'2026-05-19 09:22:32','error','',1,'2026-05-19 17:18:52','2026-05-19 17:22:32'),(8,8,'Finnhub SILVER (SLV)','https://finnhub.io/api/v1/quote?symbol=SLV&token=d862hl1r01qmuqqc9g20d862hl1r01qmuqqc9g2g','c',60,'2026-05-19 09:22:33','error','',1,'2026-05-19 17:21:01','2026-05-19 17:22:32'),(9,9,'Finnhub COPPER (CPER)','https://finnhub.io/api/v1/quote?symbol=CPER&token=d862hl1r01qmuqqc9g20d862hl1r01qmuqqc9g2g','c',60,'2026-05-19 09:22:51','error','',1,'2026-05-19 17:21:58','2026-05-19 17:22:51');
/*!40000 ALTER TABLE `data_feeds` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `orders`
--

DROP TABLE IF EXISTS `orders`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `orders` (
  `order_id` bigint unsigned NOT NULL AUTO_INCREMENT COMMENT 'Order ID',
  `user_id` int unsigned NOT NULL COMMENT 'User ID',
  `symbol_id` int unsigned NOT NULL COMMENT 'Symbol ID',
  `order_type` enum('MARKET','LIMIT') NOT NULL DEFAULT 'MARKET' COMMENT 'Order Type',
  `side` enum('BUY','SELL') NOT NULL COMMENT 'Trade Side',
  `position_effect` enum('OPEN','CLOSE') NOT NULL COMMENT 'Position Effect',
  `quantity` decimal(20,8) NOT NULL COMMENT 'Quantity',
  `price` decimal(20,8) NOT NULL COMMENT 'Price',
  `status` enum('PENDING','FILLED','CANCELLED') NOT NULL DEFAULT 'FILLED' COMMENT 'Order Status',
  `filled_quantity` decimal(20,8) NOT NULL DEFAULT '0.00000000' COMMENT 'Filled Quantity',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Created Time',
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Updated Time',
  PRIMARY KEY (`order_id`),
  KEY `idx_user_id` (`user_id`),
  KEY `idx_symbol_id` (`symbol_id`),
  KEY `idx_created_at` (`created_at`),
  CONSTRAINT `fk_orders_symbol` FOREIGN KEY (`symbol_id`) REFERENCES `symbols` (`symbol_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_orders_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`user_id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=19 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Order Table';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `orders`
--

LOCK TABLES `orders` WRITE;
/*!40000 ALTER TABLE `orders` DISABLE KEYS */;
INSERT INTO `orders` VALUES (1,1,1,'MARKET','BUY','OPEN',0.10000000,65000.00000000,'FILLED',0.10000000,'2026-04-23 12:22:35','2026-04-23 12:22:35'),(2,1,1,'MARKET','SELL','OPEN',2.00000000,65000.00000000,'FILLED',2.00000000,'2026-04-23 12:28:53','2026-04-23 12:28:53'),(3,1,1,'MARKET','SELL','CLOSE',0.05000000,65000.00000000,'FILLED',0.05000000,'2026-04-23 12:35:00','2026-04-23 12:35:00'),(4,1,2,'MARKET','SELL','OPEN',2.00000000,3500.00000000,'FILLED',2.00000000,'2026-04-23 12:40:31','2026-04-23 12:40:31'),(5,1,2,'MARKET','BUY','CLOSE',2.00000000,3500.00000000,'FILLED',2.00000000,'2026-04-23 12:40:37','2026-04-23 12:40:37'),(6,1,1,'MARKET','SELL','OPEN',0.05000000,70000.00000000,'FILLED',0.05000000,'2026-04-23 16:01:02','2026-04-23 16:01:02'),(7,1,1,'MARKET','BUY','OPEN',0.05000000,70000.00000000,'FILLED',0.05000000,'2026-04-23 16:01:51','2026-04-23 16:01:51'),(8,1,1,'MARKET','SELL','CLOSE',0.10000000,70000.00000000,'FILLED',0.10000000,'2026-04-23 16:37:59','2026-04-23 16:37:59'),(9,1,1,'MARKET','BUY','CLOSE',2.05000000,70000.00000000,'FILLED',2.05000000,'2026-04-23 16:38:00','2026-04-23 16:38:00'),(10,1,1,'MARKET','BUY','OPEN',1.00000000,70000.00000000,'FILLED',1.00000000,'2026-04-23 19:05:35','2026-04-23 19:05:35'),(11,1,2,'MARKET','SELL','OPEN',1.00000000,3500.00000000,'FILLED',1.00000000,'2026-04-23 19:05:55','2026-04-23 19:05:55'),(12,1,1,'MARKET','SELL','CLOSE',1.00000000,70000.00000000,'FILLED',1.00000000,'2026-04-23 19:06:05','2026-04-23 19:06:05'),(13,1,2,'MARKET','BUY','CLOSE',1.00000000,3500.00000000,'FILLED',1.00000000,'2026-04-23 19:06:08','2026-04-23 19:06:08');
/*!40000 ALTER TABLE `orders` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `positions`
--

DROP TABLE IF EXISTS `positions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `positions` (
  `position_id` int unsigned NOT NULL AUTO_INCREMENT COMMENT 'Position ID',
  `user_id` int unsigned NOT NULL COMMENT 'User ID',
  `symbol_id` int unsigned NOT NULL COMMENT 'Symbol ID',
  `direction` enum('LONG','SHORT') NOT NULL COMMENT 'Position Direction',
  `quantity` decimal(20,8) NOT NULL DEFAULT '0.00000000' COMMENT 'Quantity',
  `avg_entry_price` decimal(20,8) NOT NULL DEFAULT '0.00000000' COMMENT 'Avg Entry Price',
  `leverage` int unsigned NOT NULL DEFAULT '1' COMMENT 'Leverage',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Created Time',
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Updated Time',
  PRIMARY KEY (`position_id`),
  UNIQUE KEY `uk_user_symbol_direction` (`user_id`,`symbol_id`,`direction`),
  KEY `idx_symbol_id` (`symbol_id`),
  CONSTRAINT `fk_positions_symbol` FOREIGN KEY (`symbol_id`) REFERENCES `symbols` (`symbol_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_positions_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`user_id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=7 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Position Table';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `positions`
--

LOCK TABLES `positions` WRITE;
/*!40000 ALTER TABLE `positions` DISABLE KEYS */;
INSERT INTO `positions` VALUES (1,1,1,'LONG',0.00000000,70000.00000000,1,'2026-04-23 12:22:35','2026-04-23 19:06:05'),(2,1,1,'SHORT',0.00000000,65121.95121951,1,'2026-04-23 12:28:53','2026-04-23 16:38:00'),(3,1,2,'SHORT',0.00000000,3500.00000000,1,'2026-04-23 12:40:31','2026-04-23 19:06:08');
/*!40000 ALTER TABLE `positions` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `price_history`
--

DROP TABLE IF EXISTS `price_history`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `price_history` (
  `history_id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `symbol_id` int unsigned NOT NULL,
  `price` decimal(20,8) NOT NULL,
  `source_id` int unsigned DEFAULT NULL,
  `timestamp` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`history_id`),
  KEY `symbol_id` (`symbol_id`),
  KEY `source_id` (`source_id`),
  CONSTRAINT `price_history_ibfk_1` FOREIGN KEY (`symbol_id`) REFERENCES `symbols` (`symbol_id`) ON DELETE CASCADE,
  CONSTRAINT `price_history_ibfk_2` FOREIGN KEY (`source_id`) REFERENCES `price_sources` (`source_id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `price_history`
--

LOCK TABLES `price_history` WRITE;
/*!40000 ALTER TABLE `price_history` DISABLE KEYS */;
/*!40000 ALTER TABLE `price_history` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `price_sources`
--

DROP TABLE IF EXISTS `price_sources`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `price_sources` (
  `source_id` int unsigned NOT NULL AUTO_INCREMENT,
  `symbol_id` int unsigned NOT NULL,
  `name` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `url` text COLLATE utf8mb4_unicode_ci NOT NULL,
  `method` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `headers` text COLLATE utf8mb4_unicode_ci,
  `params` text COLLATE utf8mb4_unicode_ci,
  `json_path` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `refresh_interval` int NOT NULL,
  `last_refresh_at` datetime DEFAULT NULL,
  `is_active` tinyint NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`source_id`),
  KEY `symbol_id` (`symbol_id`),
  CONSTRAINT `price_sources_ibfk_1` FOREIGN KEY (`symbol_id`) REFERENCES `symbols` (`symbol_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `price_sources`
--

LOCK TABLES `price_sources` WRITE;
/*!40000 ALTER TABLE `price_sources` DISABLE KEYS */;
/*!40000 ALTER TABLE `price_sources` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `symbols`
--

DROP TABLE IF EXISTS `symbols`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `symbols` (
  `symbol_id` int unsigned NOT NULL AUTO_INCREMENT COMMENT 'Symbol ID',
  `symbol_code` varchar(20) NOT NULL COMMENT 'Symbol Code',
  `name` varchar(100) NOT NULL COMMENT 'Symbol Name',
  `description` text COMMENT 'Description',
  `current_price` decimal(20,8) NOT NULL DEFAULT '0.00000000' COMMENT 'Current Price',
  `price_precision` tinyint unsigned NOT NULL DEFAULT '2' COMMENT 'Price Precision',
  `quantity_precision` tinyint unsigned NOT NULL DEFAULT '4' COMMENT 'Quantity Precision',
  `min_quantity` decimal(20,8) NOT NULL DEFAULT '0.00010000' COMMENT 'Min Quantity',
  `is_active` tinyint(1) NOT NULL DEFAULT '1' COMMENT 'Active Status',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Created Time',
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Updated Time',
  PRIMARY KEY (`symbol_id`),
  UNIQUE KEY `uk_symbol_code` (`symbol_code`)
) ENGINE=InnoDB AUTO_INCREMENT=10 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Trading Symbol Table';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `symbols`
--

LOCK TABLES `symbols` WRITE;
/*!40000 ALTER TABLE `symbols` DISABLE KEYS */;
INSERT INTO `symbols` VALUES (1,'BTCUSD','Bitcoin / US Dollar','Bitcoin trading pair',76890.00000000,2,4,0.00010000,1,'2026-04-22 18:35:20','2026-05-19 17:20:41'),(2,'ETHUSD','Ethereum / US Dollar','Ethereum trading pair',2126.18000000,2,4,0.00100000,1,'2026-04-22 18:35:20','2026-05-19 17:20:31'),(3,'AAPL','Apple Inc.','Apple stock',297.84000000,2,2,1.00000000,1,'2026-04-22 18:35:20','2026-05-19 17:10:35'),(4,'GOOGL','Alphabet Inc.','Google stock',396.94000000,2,2,1.00000000,1,'2026-04-22 18:35:20','2026-05-19 17:13:29'),(5,'TSLA','Tesla Inc.','Tesla stock',409.99000000,2,2,1.00000000,1,'2026-04-22 18:35:20','2026-05-19 17:14:16'),(6,'USDTUSD','USDT/USD','Tether USD',0.99916900,4,4,0.00100000,1,'2026-04-23 13:04:15','2026-05-19 17:20:44'),(7,'XAU','SPDR Gold Shares',NULL,418.43000000,2,4,0.00010000,1,'2026-05-19 17:17:22','2026-05-19 17:20:15'),(8,'XAG','iShares Silver Trust',NULL,1.00000000,2,4,0.00010000,1,'2026-05-19 17:17:40','2026-05-19 17:17:40'),(9,'HG','United States Copper Index Fund',NULL,1.00000000,2,4,0.00010000,1,'2026-05-19 17:17:54','2026-05-19 17:17:54');
/*!40000 ALTER TABLE `symbols` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `system_config`
--

DROP TABLE IF EXISTS `system_config`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `system_config` (
  `config_key` varchar(50) NOT NULL COMMENT 'Config Key',
  `config_value` text NOT NULL COMMENT 'Config Value',
  `description` varchar(255) DEFAULT NULL COMMENT 'Description',
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Updated Time',
  PRIMARY KEY (`config_key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='System Config Table';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `system_config`
--

LOCK TABLES `system_config` WRITE;
/*!40000 ALTER TABLE `system_config` DISABLE KEYS */;
INSERT INTO `system_config` VALUES ('initial_balance','1000000.00','Initial balance for new users','2026-04-24 17:58:03'),('leverage_limit','5','Max leverage limit','2026-04-24 17:58:03'),('trade_fee_rate','0.001','Trading fee rate (0.1%)','2026-04-24 17:58:03');
/*!40000 ALTER TABLE `system_config` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `transactions`
--

DROP TABLE IF EXISTS `transactions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `transactions` (
  `transaction_id` bigint unsigned NOT NULL AUTO_INCREMENT COMMENT 'Transaction ID',
  `user_id` int unsigned NOT NULL COMMENT 'User ID',
  `type` enum('DEPOSIT','WITHDRAW','TRADE_PROFIT','TRADE_LOSS','FEE') NOT NULL COMMENT 'Transaction Type',
  `amount` decimal(20,8) NOT NULL COMMENT 'Amount',
  `balance_after` decimal(20,8) NOT NULL COMMENT 'Balance After',
  `reference_id` bigint unsigned DEFAULT NULL COMMENT 'Order ID',
  `description` varchar(255) DEFAULT NULL COMMENT 'Description',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Created Time',
  PRIMARY KEY (`transaction_id`),
  KEY `idx_user_id` (`user_id`),
  KEY `idx_reference_id` (`reference_id`),
  CONSTRAINT `fk_transactions_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`user_id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=30 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Transaction Record Table';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `transactions`
--

LOCK TABLES `transactions` WRITE;
/*!40000 ALTER TABLE `transactions` DISABLE KEYS */;
INSERT INTO `transactions` VALUES (1,1,'DEPOSIT',5000.00000000,15000.00000000,NULL,'Test Deposit','2026-04-23 12:17:36'),(2,1,'WITHDRAW',-2000.00000000,13000.00000000,NULL,'Test Withdraw','2026-04-23 12:18:47'),(3,1,'FEE',-6.50000000,6493.50000000,1,'Trade fee for order #1','2026-04-23 12:22:35'),(4,1,'FEE',-130.00000000,6363.50000000,2,'Trade fee for order #2','2026-04-23 12:28:53'),(5,1,'FEE',-3.25000000,9610.25000000,3,'Trade fee for close order #3','2026-04-23 12:35:00'),(6,1,'FEE',-7.00000000,9603.25000000,4,'Trade fee for order #4','2026-04-23 12:40:31'),(7,1,'FEE',-7.00000000,16596.25000000,5,'Trade fee for close order #5','2026-04-23 12:40:37'),(8,1,'DEPOSIT',100000.00000000,116596.25000000,NULL,'Test Deposit','2026-04-23 16:00:13'),(9,1,'FEE',-3.50000000,116592.75000000,6,'Trade fee for order #6','2026-04-23 16:01:02'),(10,1,'FEE',-3.50000000,113089.25000000,7,'Trade fee for order #7','2026-04-23 16:01:51'),(11,1,'TRADE_PROFIT',243.00000000,120332.25000000,8,'Close position profit from order #8','2026-04-23 16:37:59'),(12,1,'FEE',-7.00000000,120332.25000000,8,'Trade fee for close order #8','2026-04-23 16:37:59'),(13,1,'TRADE_LOSS',-10143.50000000,253688.75000000,9,'Close position loss from order #9','2026-04-23 16:38:00'),(14,1,'FEE',-143.50000000,253688.75000000,9,'Trade fee for close order #9','2026-04-23 16:38:00'),(15,1,'FEE',-70.00000000,183618.75000000,10,'Trade fee for order #10','2026-04-23 19:05:35'),(16,1,'FEE',-3.50000000,183615.25000000,11,'Trade fee for order #11','2026-04-23 19:05:55'),(17,1,'FEE',-70.00000000,253545.25000000,12,'Trade fee for close order #12','2026-04-23 19:06:05'),(18,1,'FEE',-3.50000000,257041.75000000,13,'Trade fee for close order #13','2026-04-23 19:06:08'),(19,1,'WITHDRAW',-1.00000000,257040.75000000,NULL,'Test Withdraw','2026-04-23 19:06:18'),(20,1,'WITHDRAW',-100000.00000000,157040.75000000,NULL,'Test Withdraw','2026-04-23 19:06:28'),(21,1,'WITHDRAW',-150000.00000000,7040.75000000,NULL,'Test Withdraw','2026-04-23 19:06:32'),(22,1,'WITHDRAW',-7040.00000000,0.75000000,NULL,'Test Withdraw','2026-04-23 19:06:38'),(23,1,'WITHDRAW',-0.75000000,0.00000000,NULL,'Test Withdraw','2026-04-23 19:06:42'),(24,1,'DEPOSIT',1000000.00000000,1000000.00000000,NULL,'Test Deposit','2026-04-23 19:06:50');
/*!40000 ALTER TABLE `transactions` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `users`
--

DROP TABLE IF EXISTS `users`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `users` (
  `user_id` int unsigned NOT NULL AUTO_INCREMENT COMMENT 'User ID',
  `username` varchar(50) NOT NULL COMMENT 'Login Username',
  `password_hash` varchar(255) NOT NULL COMMENT 'Encrypted Password',
  `email` varchar(100) DEFAULT NULL COMMENT 'Email Address',
  `role` enum('user','admin') NOT NULL DEFAULT 'user' COMMENT 'User Role: user/admin',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Created Time',
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Updated Time',
  PRIMARY KEY (`user_id`),
  UNIQUE KEY `uk_username` (`username`)
) ENGINE=InnoDB AUTO_INCREMENT=15 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='User Table';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `users`
--

LOCK TABLES `users` WRITE;
/*!40000 ALTER TABLE `users` DISABLE KEYS */;
INSERT INTO `users` VALUES (1,'testuser','$5$rounds=535000$k1e6hUWGIfpkE2Cq$mibU.h.FUuPtyfeTOCXRyjqMwzZu3L6pMeXGIPOIe90','test@example.com','user','2026-04-23 00:57:08','2026-04-23 00:57:08'),(2,'admin','$5$rounds=535000$8mgYHwo0rmlpSMnE$5vIY7W103MiODFR0WP7OgCkxBIXo5fjOESSdebOknM6','admin@example.com','admin','2026-04-23 12:42:14','2026-04-23 12:42:14');
/*!40000 ALTER TABLE `users` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-05-20 16:08:55
