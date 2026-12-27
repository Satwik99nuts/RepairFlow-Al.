CREATE TABLE IF NOT EXISTS customers (
  id int PRIMARY KEY, blocked boolean DEFAULT false);
CREATE TABLE IF NOT EXISTS technicians (id text PRIMARY KEY);
CREATE TABLE IF NOT EXISTS visits (
  customer int REFERENCES customers, day date, original text, status text,
  PRIMARY KEY(customer,day));
CREATE TABLE IF NOT EXISTS waiting_list (
  customer int REFERENCES customers, day date, promoted boolean,
  PRIMARY KEY(customer,day));
CREATE TABLE IF NOT EXISTS call_responses (
  event text PRIMARY KEY, customer int REFERENCES customers, payload jsonb NOT NULL);
CREATE TABLE IF NOT EXISTS final_schedule (
  day date NOT NULL, tech text REFERENCES technicians NOT NULL,
  slot int NOT NULL CHECK (slot IN (9,11,14,16)), customer int NOT NULL,
  PRIMARY KEY(day,tech,slot), UNIQUE(day,customer),
  FOREIGN KEY(customer,day) REFERENCES visits(customer,day));
