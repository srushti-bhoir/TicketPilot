# TicketPilot – AI-Powered Order Support Assistant

TicketPilot is a beginner-friendly AI tool-calling project built using Python and the Groq API.

It demonstrates how a Large Language Model (LLM) can understand a customer's question, select an appropriate Python function, retrieve information, and generate a natural-language response.

## Features

- AI-powered tool selection using the Groq API.
- Python function for checking order status.
- Sample database containing five orders.
- JSON-based function/tool schema.
- Handles unknown order IDs.
- Generates customer-friendly responses.

## Technologies Used

- Python
- Groq API
- Groq Python SDK
- python-dotenv
- JSON

## Project Structure

```text
TicketPilot/
│
├── main.py
├── .env
├── .gitignore
└── README.md
```

## Setup Instructions

### 1. Clone the repository

```bash
git clone https://github.com/srushti-bhoir/TicketPilot.git
cd TicketPilot
```

### 2. Install dependencies

```bash
pip install groq python-dotenv
```

### 3. Configure your API key

Create a `.env` file in the project folder:

```env
GROQ_API_KEY=your_groq_api_key_here
```

Replace the placeholder with your own Groq API key.

**Never upload your actual API key to GitHub.**

### 4. Run the project

```bash
python main.py
```

## Example

**Customer query:**

"What is the status of order A123?"

**Example response:**

"Order A123 is Shipped and is scheduled to be delivered on 28 December 2026."

For an unknown order ID, the system returns an order-not-found result.

## How It Works

1. The customer asks a question.
2. The LLM analyses the request.
3. The LLM selects the `lookup_order_status` tool.
4. Python executes the function.
5. The function returns the order information.
6. The result is sent back to the LLM.
7. The LLM generates a natural-language response.

## Learning Objective

This project was developed as part of a Week 1 AI Engineering task to understand LLM API integration, function calling, JSON tool schemas, and connecting AI models with Python functions.

---

**Project:** TicketPilot  
**Status:** First tool-calling prototype completed.