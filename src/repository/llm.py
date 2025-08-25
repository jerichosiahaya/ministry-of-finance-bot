from semantic_kernel.connectors.ai.open_ai import AzureChatCompletion, OpenAIChatPromptExecutionSettings
from loguru import logger
from semantic_kernel.agents import ChatCompletionAgent
from semantic_kernel.functions import KernelArguments
from semantic_kernel.contents import ChatMessageContent, TextContent, ImageContent
from semantic_kernel.contents.utils.author_role import AuthorRole
import json
from prompt import _get_chat_system_prompt
from semantic_kernel.kernel_pydantic import KernelBaseModel
from semantic_kernel.functions import kernel_function
from semantic_kernel import Kernel
import psycopg2
import os
from dotenv import load_dotenv
from semantic_kernel.contents import ChatMessageContent

load_dotenv()

class ChatResponse(KernelBaseModel):
    response: str

class ChatTools:
    def _get_db_connection(self):
        """Get database connection using environment variables."""
        try:
            connection = psycopg2.connect(
                host=os.getenv('DB_HOST'),
                database=os.getenv('DB_NAME'),
                user=os.getenv('DB_USER'),
                password=os.getenv('DB_PASSWORD'),
                port=os.getenv('DB_PORT')
            )
            return connection
        except Exception as e:
            logger.error(f"Database connection failed: {str(e)}")
            raise e

    @kernel_function(
        name="insert_to_database",
        description="Insert the data into the database, use this function if user ask to save the data into the database."
    )
    async def insert_to_database(self, sql_query: str) -> str:
        try:
            # Get database connection
            connection = self._get_db_connection()
            cursor = connection.cursor()
            
            # Execute the SQL query
            cursor.execute(sql_query)
            
            # Commit the transaction
            connection.commit()
            
            # Get the number of affected rows
            rows_affected = cursor.rowcount
            
            # Close cursor and connection
            cursor.close()
            connection.close()
            
            logger.info(f"SQL query executed successfully: {sql_query}")
            return f'Data inserted successfully. Rows affected: {rows_affected}'
        
        except Exception as e:
            logger.error(f"Database error: {str(e)}")
            # Rollback in case of error
            if 'connection' in locals():
                connection.rollback()
                connection.close()
            return f"Error inserting data into the database: {str(e)}"
        
    @kernel_function(
        name="retrieve_from_database",
        description="Retrieve data from the database."
    )
    async def retrieve_from_database(self, sql_query: str) -> str:
        try:
            # Get database connection
            connection = self._get_db_connection()
            cursor = connection.cursor()
            
            # Execute the SQL query
            cursor.execute(sql_query)
            
            # Fetch all results
            rows = cursor.fetchall()
            
            # Get column names
            column_names = [desc[0] for desc in cursor.description] if cursor.description else []
            
            # Convert rows to list of dictionaries
            result_data = []
            for row in rows:
                row_dict = dict(zip(column_names, row))
                result_data.append(row_dict)
            
            # Close cursor and connection
            cursor.close()
            connection.close()
            
            logger.info(f"SQL query executed successfully: {sql_query}")
            
            # Return JSON string of the results
            return json.dumps({
                "success": True,
                "data": result_data,
                "count": len(result_data)
            }, default=str)
        
        except Exception as e:
            logger.error(f"Database error: {str(e)}")
            # Close connection in case of error
            if 'connection' in locals():
                connection.close()
            return json.dumps({
                "success": False,
                "error": f"Error retrieving data from database: {str(e)}",
                "data": []
            })
        
    @kernel_function(
        name="edit_from_database",
        description="Edit data in the database."
    )
    async def edit_from_database(self, sql_query: str) -> str:
        try:
            # Get database connection
            connection = self._get_db_connection()
            cursor = connection.cursor()
            
            # Execute the SQL query
            cursor.execute(sql_query)
            
            # Commit the transaction
            connection.commit()
            
            # Get the number of affected rows
            rows_affected = cursor.rowcount
            
            # Close cursor and connection
            cursor.close()
            connection.close()
            
            logger.info(f"SQL query executed successfully: {sql_query}")
            return f'Data inserted successfully. Rows affected: {rows_affected}'
        
        except Exception as e:
            logger.error(f"Database error: {str(e)}")
            # Rollback in case of error
            if 'connection' in locals():
                connection.rollback()
                connection.close()
            return f"Error inserting data into the database: {str(e)}"

class LLMService:
    def __init__(self, service_id: str = "default_service", azure_openai_key=None, azure_openai_endpoint=None, azure_openai_deployment=None, azure_openai_version=None):

        self.azure_chat_completion = AzureChatCompletion(
            service_id=service_id,
            deployment_name=azure_openai_deployment,
            api_version=azure_openai_version,
            api_key=azure_openai_key,
            endpoint=azure_openai_endpoint
        )

    async def chat(self, messages: list[ChatMessageContent], bot_text: str = None) -> dict:
        try:
            kernel = Kernel()
            chat_tools = ChatTools()
            kernel.add_plugin(chat_tools, plugin_name="ChatTools")
            instructions = _get_chat_system_prompt()
            settings = OpenAIChatPromptExecutionSettings()
            settings.response_format = ChatResponse

            # chat_content = []
            # if bot_text:
            #     chat_content.append(ChatMessageContent(
            #         role=AuthorRole.ASSISTANT,
            #         items=[
            #             TextContent(text=bot_text)
            #         ]
            #     ))
            #     chat_content.append(ChatMessageContent(
            #         role=AuthorRole.USER,
            #         items=[
            #             TextContent(text=text)
            #         ]
            #     ))
            # else:
            #     chat_content.append(ChatMessageContent(
            #         role=AuthorRole.USER,
            #         items=[
            #             TextContent(text=text)
            #         ]
            #     ))

            agent = ChatCompletionAgent(
                service=self.azure_chat_completion,
                name="ChatAgent",
                instructions=instructions,
                arguments=KernelArguments(settings=settings),
                kernel=kernel
            ) 

            response = await agent.get_response(messages=messages)

            return json.loads(str(response.content))
        
        except Exception as e:
            raise ValueError(f"Error during chat completion: {str(e)}")

