"use strict";

// Saved output from the local CLI on the bundled catalog.
const examples = {
  "issues": {
    "request": "Find the open login issue and update its assignee to Jordan",
    "clauses": [
      "Find the open login issue",
      "update its assignee to Jordan"
    ],
    "candidates": 18,
    "tools": [
      {
        "id": "issues.assign",
        "definition": {
          "name": "Assign an issue",
          "description": "Set the assignee or owner of an existing issue.",
          "parameters": [
            "issue_id",
            "user_id"
          ]
        }
      },
      {
        "id": "issues.search",
        "definition": {
          "name": "Search issues",
          "description": "Find matching issues by status, priority, assignee, or text.",
          "parameters": [
            "status",
            "priority",
            "text"
          ]
        }
      },
      {
        "id": "issues.comment",
        "definition": {
          "name": "Add a comment to an issue",
          "description": "Post an update on an existing issue thread.",
          "parameters": [
            "issue_id",
            "body"
          ]
        }
      },
      {
        "id": "issues.create",
        "definition": {
          "name": "Create an issue",
          "description": "File a new issue with a title, description and project.",
          "parameters": [
            "title",
            "description",
            "project_id"
          ]
        }
      },
      {
        "id": "issues.get",
        "definition": {
          "name": "Get issue details",
          "description": "Read an issue description, priority and comments by issue ID.",
          "parameters": [
            "issue_id"
          ]
        }
      },
      {
        "id": "issues.change_status",
        "definition": {
          "name": "Change issue status",
          "description": "Move an issue to a different workflow state.",
          "parameters": [
            "issue_id",
            "transition_id"
          ]
        }
      },
      {
        "id": "issues.transitions",
        "definition": {
          "name": "List issue transitions",
          "description": "List the valid status changes for an existing issue.",
          "parameters": [
            "issue_id"
          ]
        }
      },
      {
        "id": "messages.send",
        "definition": {
          "name": "Send a message",
          "description": "Send a text update to a user or a team channel.",
          "parameters": [
            "recipient",
            "text"
          ]
        }
      },
      {
        "id": "billing.refund",
        "definition": {
          "name": "Issue a refund",
          "description": "Create a refund against a captured payment.",
          "parameters": [
            "payment_id",
            "amount"
          ]
        }
      },
      {
        "id": "documents.create",
        "definition": {
          "name": "Create a document",
          "description": "Save a draft document in a project folder.",
          "parameters": [
            "title",
            "body",
            "folder_id"
          ]
        }
      }
    ]
  },
  "orders": {
    "request": "Find the latest order for a customer and retrieve the payment receipt",
    "clauses": [
      "Find the latest order for a customer",
      "retrieve the payment receipt"
    ],
    "candidates": 18,
    "tools": [
      {
        "id": "orders.receipt",
        "definition": {
          "name": "Get an order receipt",
          "description": "Retrieve the receipt and payment reference for a completed order.",
          "parameters": [
            "order_id"
          ]
        }
      },
      {
        "id": "orders.search",
        "definition": {
          "name": "Find an order",
          "description": "Look up a customer's orders by email address or order number.",
          "parameters": [
            "email",
            "order_id"
          ]
        }
      },
      {
        "id": "billing.refund",
        "definition": {
          "name": "Issue a refund",
          "description": "Create a refund against a captured payment.",
          "parameters": [
            "payment_id",
            "amount"
          ]
        }
      },
      {
        "id": "calendar.events",
        "definition": {
          "name": "List calendar events",
          "description": "Find scheduled meetings between two dates.",
          "parameters": [
            "start",
            "end"
          ]
        }
      },
      {
        "id": "documents.create",
        "definition": {
          "name": "Create a document",
          "description": "Save a draft document in a project folder.",
          "parameters": [
            "title",
            "body",
            "folder_id"
          ]
        }
      },
      {
        "id": "calendar.schedule",
        "definition": {
          "name": "Schedule a meeting",
          "description": "Create a meeting and invite participants.",
          "parameters": [
            "date",
            "title",
            "attendees"
          ]
        }
      },
      {
        "id": "documents.search",
        "definition": {
          "name": "Search documents",
          "description": "Locate a document by title, tags or full text.",
          "parameters": [
            "query"
          ]
        }
      },
      {
        "id": "documents.get",
        "definition": {
          "name": "Read a document",
          "description": "Fetch the contents of an existing document by ID.",
          "parameters": [
            "document_id"
          ]
        }
      },
      {
        "id": "issues.get",
        "definition": {
          "name": "Get issue details",
          "description": "Read an issue description, priority and comments by issue ID.",
          "parameters": [
            "issue_id"
          ]
        }
      },
      {
        "id": "directory.lookup",
        "definition": {
          "name": "Find a teammate",
          "description": "Look up a person's account ID by their name or email address.",
          "parameters": [
            "name"
          ]
        }
      }
    ]
  }
};
