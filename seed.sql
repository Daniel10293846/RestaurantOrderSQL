-- Sample data so you have something to query.
INSERT INTO customers (name, email) VALUES
  ('Alice', 'alice@example.com'),
  ('Ben',   'ben@example.com'),
  ('Chloe', 'chloe@example.com');

INSERT INTO restaurants (name, cuisine, area) VALUES
  ('Dragon Noodle Bar', 'Chinese', 'Paddington'),
  ('Pizza Piazza',      'Italian', 'South Kensington'),
  ('Curry Corner',      'Indian',  'Paddington');

INSERT INTO menu_items (restaurant_id, name, price_pence) VALUES
  (1, 'Beef Noodle Soup', 1150),
  (1, 'Pork Dumplings',    650),
  (2, 'Margherita',        999),
  (2, 'Garlic Bread',      450),
  (3, 'Chicken Tikka',    1250),
  (3, 'Naan',              300);

INSERT INTO orders (customer_id, restaurant_id, status) VALUES
  (1, 1, 'delivered'),
  (1, 2, 'delivered'),
  (2, 1, 'on_the_way'),
  (3, 3, 'placed'),
  (2, 1, 'delivered');

INSERT INTO order_items (order_id, menu_item_id, quantity) VALUES
  (1, 1, 1), (1, 2, 2),
  (2, 3, 1), (2, 4, 1),
  (3, 1, 2),
  (4, 5, 1), (4, 6, 2),
  (5, 2, 3);
