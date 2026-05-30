export type ExpirationType = "AM" | "PM" | "UNKNOWN";
export type BrokerMode = "paper" | "dry_run_live" | "live";
export type PositionStatus =
  | "WATCHING"
  | "ORDER_PENDING"
  | "OPEN"
  | "TAKE_PROFIT_SIGNAL"
  | "STOP_LOSS_SIGNAL"
  | "DELTA_BREACH_SIGNAL"
  | "EXPIRATION_RISK_SIGNAL"
  | "CLOSING_ORDER_PENDING"
  | "CLOSED"
  | "ERROR";

