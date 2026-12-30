const { fetchData } = require("./api_client");

async function main() {
    try {
        const ticketUrl =
            "https://jsonplaceholder.typicode.com/posts/15";

        console.log("Requesting support ticket...");

        const ticket = await fetchData(ticketUrl);

        const customerId = ticket.userId;

        console.log("Customer ID:", customerId);

        if (!Number.isInteger(customerId) || customerId <= 0) {
            throw new Error("Invalid customer ID");
        }

        const customerUrl =
            `https://jsonplaceholder.typicode.com/users/${customerId}`;

        console.log("Requesting customer details...");

        const customer = await fetchData(customerUrl);

        if (customer.id !== customerId) {
            throw new Error("Customer ID mismatch");
        }

        const combinedData = {
            ticket_id: ticket.id,
            ticket_title: ticket.title,
            customer_id: customerId,
            customer_name: customer.name,
            customer_email: customer.email
        };

        console.log("Final combined data:");
        console.log(JSON.stringify(combinedData, null, 4));

    } catch (error) {
        console.error("Workflow failed:", error.message);
        process.exitCode = 1;
    }
}

main();