from azure.cosmos import CosmosClient, PartitionKey
from datetime import datetime
from typing import List, Dict, Optional
import uuid

class CosmosDB:
    def __init__(self, endpoint: str, key: str, database_name: str, container_name: str):
        """
        Initialize CosmosDB connection for chat history.
        
        Args:
            endpoint (str): Azure Cosmos DB endpoint URL
            key (str): Azure Cosmos DB access key
            database_name (str): Name of the database
            container_name (str): Name of the container
        """
        self.client = CosmosClient(endpoint, key)
        self.database = self.client.get_database_client(database_name)
        self.container = self.database.get_container_client(container_name)

    def insert_chat_history(self, message: str, role: str, chat_id: str) -> Dict:
        """
        Insert a new chat message into history.
        
        Args:
            conversation_id (str): Unique identifier for the conversation
            message (str): The chat message content
            role (str): Role of the sender (e.g., 'user', 'assistant')
            
        Returns:
            Dict: The created item
        """
        chat_item = {
            'id': str(uuid.uuid4()),
            'message': message,
            'role': role,
            'chatId': chat_id,
            'timestamp': datetime.utcnow().isoformat(),
        }
        
        return self.container.create_item(body=chat_item)

    def get_chat_history(self, chat_id: str, limit: Optional[int] = None) -> List[Dict]:
        """
        Retrieve chat history for a specific conversation.
        
        Args:
            chat_id (str): Unique identifier for the conversation
            limit (Optional[int]): Maximum number of messages to retrieve
            
        Returns:
            List[Dict]: List of chat messages ordered by timestamp
        """
        query = "SELECT * FROM c WHERE c.chatId = @chatId ORDER BY c.timestamp DESC"
        parameters = [{"name": "@chatId", "value": chat_id}]

        if limit:
            query += f" OFFSET 0 LIMIT {limit}"
        
        items = list(self.container.query_items(
            query=query,
            parameters=parameters,
            enable_cross_partition_query=True
        ))
        
        return items
    
# if __name__ == "__main__":
#     from dotenv import load_dotenv
#     import os
#     load_dotenv()
#     import uuid
#     cosmosdb_service = CosmosDBChat(
#         endpoint=os.getenv("COSMOSDB_ENDPOINT"),
#         key=os.getenv("COSMOSDB_KEY"),
#         database_name=os.getenv("COSMOSDB_DATABASE"),
#         container_name=os.getenv("COSMOSDB_CONTAINER")
#     )

#     # cosmosdb_service.insert_chat_history(
#     #     message="Hello, this is a test message.",
#     #     role="user"
#     # )

#     result = cosmosdb_service.get_chat_history(
#         chat_id="-1002372840278",
#         limit=10
#     )

#     print('done')
