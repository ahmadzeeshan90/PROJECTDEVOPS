-- Prediction history written by the PHP gateway. Created automatically on first use,
-- and by the MySQL container at first start (docker-entrypoint-initdb.d).
CREATE TABLE IF NOT EXISTS predictions (
  id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  request_id          CHAR(16)        NOT NULL COMMENT 'X-Request-Id of the gateway call',
  source              VARCHAR(10)     NOT NULL COMMENT 'single or batch',
  configuration       VARCHAR(32)     NOT NULL COMMENT 'feature configuration, e.g. 33 features',
  prediction          VARCHAR(16)     NOT NULL COMMENT 'Benign or Malware',
  class_id            TINYINT         NULL,
  confidence          DOUBLE          NULL,
  benign_probability  DOUBLE          NULL,
  malware_probability DOUBLE          NULL,
  model_version       VARCHAR(32)     NULL,
  feature_count       SMALLINT        NOT NULL,
  features            JSON            NOT NULL COMMENT 'input feature values',
  latency_ms          DOUBLE          NULL COMMENT 'gateway + model time',
  created_at          TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_created_at (created_at),
  KEY idx_prediction (prediction),
  KEY idx_configuration (configuration)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
