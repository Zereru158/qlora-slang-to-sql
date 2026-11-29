CREATE TABLE customers (
    id INTEGER PRIMARY KEY,
    company_name TEXT NOT NULL,
    nip TEXT NOT NULL,
    tier TEXT NOT NULL CHECK (tier IN ('standard', 'vip', 'blocked')),
    last_active_at TEXT NOT NULL
);

CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    status TEXT NOT NULL CHECK (status IN ('draft', 'abandoned', 'paid', 'cancelled')),
    total_net REAL NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE shipments (
    id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    carrier TEXT NOT NULL CHECK (carrier IN ('DPD', 'DHL', 'InPost', 'UPS')),
    status TEXT NOT NULL CHECK (status IN ('pending', 'in_transit', 'delivered', 'delayed', 'returned')),
    promised_date TEXT NOT NULL,
    delivered_date TEXT
);

CREATE TABLE invoices (
    id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    due_date TEXT NOT NULL,
    paid_at TEXT,
    gross_amount REAL NOT NULL
);

INSERT INTO customers (id, company_name, nip, tier, last_active_at) VALUES
(1, 'TransLog Sp. z o.o.', '5260250995', 'vip', '2026-11-20'),
(2, 'EuroFreight S.A.', '7811861610', 'standard', '2026-11-15'),
(3, 'Martwy Klient Sp. j.', '1112223344', 'standard', '2026-04-10'),
(4, 'FastCargo Polska', '9998887766', 'blocked', '2026-02-01'),
(5, 'Spedycja Zachód', '5554443322', 'vip', '2026-11-28');

INSERT INTO orders (id, customer_id, status, total_net, created_at) VALUES
(101, 1, 'paid', 4500.00, '2026-11-18'),
(102, 2, 'abandoned', 1200.00, '2026-11-22'),
(103, 1, 'paid', 8900.00, '2026-10-14'),
(104, 3, 'cancelled', 640.00, '2026-05-02'),
(105, 5, 'paid', 3100.00, '2026-11-26'),
(106, 2, 'abandoned', 2750.00, '2026-11-27');

INSERT INTO shipments (id, order_id, carrier, status, promised_date, delivered_date) VALUES
(201, 101, 'DPD', 'delivered', '2026-11-20', '2026-11-20'),
(202, 103, 'DHL', 'delayed', '2026-10-17', NULL),
(203, 105, 'InPost', 'in_transit', '2026-11-30', NULL),
(204, 104, 'DPD', 'returned', '2026-05-05', NULL);

INSERT INTO invoices (id, order_id, due_date, paid_at, gross_amount) VALUES
(301, 101, '2026-12-02', '2026-11-19', 5535.00),
(302, 103, '2026-10-28', NULL, 10947.00),
(303, 105, '2026-12-10', NULL, 3813.00);
