CREATE KEYSPACE IF NOT EXISTS app
  WITH replication = {'class': 'NetworkTopologyStrategy', 'dc1': 3};