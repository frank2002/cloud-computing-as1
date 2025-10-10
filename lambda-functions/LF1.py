import json
import boto3

def handle_greeting(intent_request):
    return {
        "sessionState": {
            "dialogAction": {
                "type": "Close"
            },
            "intent": {
                "name": "GreetingIntent",
                "state": "Fulfilled"
            }
        },
        "messages": [
            {
                "contentType": "PlainText",
                "content": "Hi there, how can I help?"
            }
        ]
    }

def handle_thank_you(intent_request):
    return {
        "sessionState": {
            "dialogAction": {
                "type": "Close"
            },
            "intent": {
                "name": "ThankYouIntent",
                "state": "Fulfilled"
            }
        },
        "messages": [
            {
                "contentType": "PlainText",
                "content": "You're welcome."
            }
        ]
    }

def handle_dining_suggestions(intent_request):
    slots = intent_request['sessionState']['intent']['slots']
    

    if intent_request['invocationSource'] == 'DialogCodeHook':
        pass

    if intent_request['invocationSource'] == 'FulfillmentCodeHook':
        sqs = boto3.client('sqs')
        queue_url = 'https://sqs.us-east-1.amazonaws.com/101641287508/Q1'
        
        message_body = json.dumps({
            'Location': slots['Location']['value']['interpretedValue'],
            'Cuisine': slots['Cuisine']['value']['interpretedValue'],
            'NumberOfPeople': slots['NumberOfPeople']['value']['interpretedValue'],
            'DiningTime': slots['DiningTime']['value']['interpretedValue'],
            'Email': slots['Email']['value']['interpretedValue']
        })
        
        sqs.send_message(
            QueueUrl=queue_url,
            MessageBody=message_body
        )
        
        return {
            "sessionState": {
                "dialogAction": {
                    "type": "Close"
                },
                "intent": {
                    "name": "DiningSuggestionsIntent",
                    "state": "Fulfilled"
                }
            },
            "messages": [
                {
                    "contentType": "PlainText",
                    "content": "You're all set. Expect my suggestions shortly! Have a good day."
                }
            ]
        }
    
    return {
        "sessionState": {
            "dialogAction": {
                "type": "Delegate"
            },
            "intent": {
                "name": "DiningSuggestionsIntent",
                "slots": slots
            }
        }
    }

def dispatch(intent_request):
    intent_name = intent_request['sessionState']['intent']['name']
    
    if intent_name == 'GreetingIntent':
        return handle_greeting(intent_request)
    elif intent_name == 'ThankYouIntent':
        return handle_thank_you(intent_request)
    elif intent_name == 'DiningSuggestionsIntent':
        return handle_dining_suggestions(intent_request)
        
    raise Exception('Intent with name ' + intent_name + ' not supported')

def lambda_handler(event, context):
    return dispatch(event)