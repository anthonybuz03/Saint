function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

async function main() {
    console.log("Starting retry practice...");

    for (let attempt = 1; attempt <= 3; attempt++) {
        console.log("Attempt:", attempt);

        if (attempt === 3) {
            console.log("Maximum attempts reached.");
            break;
        }

        const delay = 2 ** (attempt - 1);

        console.log(`Retrying in ${delay} seconds...`);

        await sleep(delay * 1000);
    }

    console.log("Retry practice completed.");
}

main();