# TechZone – Helpdesk Agent

## 1. Business Overview

**TechZone** is a fictional online store specializing in electronic devices and computer accessories, including laptops, keyboards, mice, monitors, and headphones.

This project implements a minimal AI-powered Helpdesk Agent that assists customers with common inquiries related to orders, products, and inventory.

## 2. Common Customer Requests

The Helpdesk Agent is designed to handle the following five types of customer requests:

| No. | Request Type | Description | Example |
|---|---|---|---|
| 1 | Order Status Inquiry | Customers want to check the current status of their orders. | "Where is my order ORD1001?" |
| 2 | Order Information | Customers want to retrieve details about an order, such as purchased products, total price, and delivery information. | "Can you show me the details of order ORD1002?" |
| 3 | Product Availability | Customers ask whether a particular product is currently in stock. | "Is the Logitech MX Master 3S available?" |
| 4 | Product Stock Quantity | Customers want to know how many units of a product are currently available. | "How many Dell monitors are left in stock?" |
| 5 | Order Support / Cancellation | Customers need assistance with canceling an order or resolving an issue related to an existing order. | "I want to cancel my order ORD1003. My phone number is 0901234567." |

## 3. Helpdesk Agent Capabilities

The agent is expected to:

- Classify customer requests into predefined intents.
- Extract relevant entities, including order IDs and phone numbers.
- Retrieve order information from a mock JSON database.
- Check product availability and stock quantities.
- Handle requests using a step-budgeted agent loop with loop detection.
- Clearly report when a request cannot be completed.

## 4. Project Scope

This project uses fictional business information and mock JSON datasets. It does not connect to any real e-commerce platform or customer database.
