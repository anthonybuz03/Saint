async function fetchTicket() {
    console.log("Requesting support ticket...");

    const response = await fetch(
        "https://jsonplaceholder.typicode.com/posts/15"
    );

    console.log("Status code:", response.status);

    if (!response.ok) {
    throw new Error(`HTTP error: ${response.status}`);
}

    const ticket = await response.json();

    return ticket;
}

async function main() {
    try {
        const ticket = await fetchTicket();

        console.log("Ticket retrieved:");
        console.log(ticket);

    } catch (error) {
        console.log("Request failed:", error.message);
    }
}

main();