import json
import boto3
import random

lex_client = boto3.client('lexv2-runtime')

def lambda_handler(event, context):
    bot_id = 'QAB67JYRUM'
    bot_alias_id = 'TSTALIASID'
    locale_id = 'en_US'
    
    
    body = json.loads(event.get('body', '{}'))
    session_id = body.get('sessionId', 'default-session')
    user_message = body.get('messages', [{}])[0].get('unstructured', {}).get('text', '')

    if not user_message:
        return {
            'statusCode': 400,
            'body': json.dumps({'error': 'No message found in request'})
        }

    try:
        lex_response = lex_client.recognize_text(
            botId=bot_id,
            botAliasId=bot_alias_id,
            localeId=locale_id,
            sessionId=session_id,
            text=user_message
        )
    except Exception as e:
        print(f"Error calling Lex: {e}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': 'Failed to communicate with Lex bot'})
        }

    messages_from_lex = lex_response.get('messages', [])
    
    response_body = {
        'messages': []
    }
    for msg in messages_from_lex:
        response_body['messages'].append({
            'type': 'unstructured',
            'unstructured': {
                'text': msg.get('content', '')
            }
        })

    return {
        'statusCode': 200,
        'headers': {
            'Access-Control-Allow-Origin': '*',
            'Access-Control-Allow-Headers': 'Content-Type',
            'Access-Control-Allow-Methods': 'OPTIONS,POST'
        },
        'body': json.dumps(response_body)
    }