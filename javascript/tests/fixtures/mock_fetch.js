// Replaces globalThis.fetch before a workflow script runs, so its exit codes can
// be tested offline. Preload with: node --require ./tests/fixtures/mock_fetch.js <script>
//
// MOCK_MODE:
//   success    - returns post 15 and user 2 (copied from jsonplaceholder)
//   404        - every request returns HTTP 404
//   econnreset - every request fails with a transient network error (ECONNRESET)
const mode = process.env.MOCK_MODE;

const fixtures = {
    "/posts/15": {
        userId: 2,
        id: 15,
        title: "eveniet quod temporibus",
        body: "reprehenderit quos placeat\nvelit minima officia dolores impedit repudiandae molestiae nam\nvoluptas recusandae quis delectus\nofficiis harum fugiat vitae"
    },
    "/users/2": {
        id: 2,
        name: "Ervin Howell",
        username: "Antonette",
        email: "Shanna@melissa.tv"
    }
};

globalThis.fetch = async url => {
    if (mode === "success") {
        const data = fixtures[new URL(url).pathname];
        if (!data) return new Response("not found", { status: 404 });
        return new Response(JSON.stringify(data), { status: 200, headers: { "Content-Type": "application/json" } });
    }
    if (mode === "404") {
        return new Response("not found", { status: 404 });
    }
    if (mode === "econnreset") {
        throw new TypeError("fetch failed", { cause: Object.assign(new Error("read ECONNRESET"), { code: "ECONNRESET" }) });
    }
    throw new Error(`mock_fetch: unknown MOCK_MODE "${mode}"`);
};
