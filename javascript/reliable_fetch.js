const { fetchData } = require("./api_client");

async function main() {
    try {
        const url = "https://jsonplaceholder.typicode.com/posts/15";

        const data = await fetchData(url);

        console.log("Data retrieved:");
        console.log(data);

    } catch (error) {
        console.error("Request failed:", error.message);
        process.exitCode = 1;
    }
}

main();