
# Database Setup Commands
# Create the database
sudo -u postgres createdb xswarm

# Create the user and set password
sudo -u postgres psql -c "CREATE USER harun WITH PASSWORD 'nsungi';"

## Grant privileges
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE xswarm TO harun;"

# Connect to the database to verify
psql -h localhost -U harun -d xswarm

# Command to run he database
python setup_database.py

# comand to run migration script
python migrate_config.py

# comand to cleanup the duplicated agents
python direct_insert_agents.py

# comand to insert agents data
python direct_insert_agents.py

# test Redis connection
python test_redis.py

