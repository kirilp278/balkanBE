# This file is for all the settings used in the server
# If you want to change the defaults it's recommended to create a settings_local.py
# file in this dictionary and import it at the end of this file

# This setting is to prevent hackers from making bytearrays taking the entire ram of 
# the server

server_host_ip =  "0.0.0.0"
server_host_port = 8008

MAX_REQUEST_SIZE = 10 * 1024 * 1024 # 10 MB


