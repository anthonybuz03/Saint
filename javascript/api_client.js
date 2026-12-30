function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

// System/undici error codes that indicate a temporary network problem.
// ENOTFOUND is deliberately excluded: it usually means a misspelled host.
const transientNetworkCodes = [
    "ECONNRESET",
    "EPIPE",
    "UND_ERR_SOCKET",
    "ECONNREFUSED",
    "ETIMEDOUT",
    "UND_ERR_CONNECT_TIMEOUT",
    "ENETUNREACH",
    "EHOSTUNREACH",
    "ENETDOWN",
    "EAI_AGAIN"
];

// fetch() reports every network failure as TypeError("fetch failed") with the
// real reason on error.cause.code. Programming errors (bad URL, bad headers)
// are also TypeErrors, but carry a different code or none, so we classify by
// code only. A cause may be an AggregateError holding one error per address.
function getNetworkErrorCodes(error) {
    if (error === null || typeof error !== "object") {
        return [];
    }

    if (error.name !== "TypeError" || !error.cause) {
        return [];
    }

    const causes = [error.cause];

    if (Array.isArray(error.cause.errors)) {
        causes.push(...error.cause.errors);
    }

    return causes
        .map(cause => cause && cause.code)
        .filter(code => typeof code === "string");
}

function isTransientNetworkError(error) {
    return getNetworkErrorCodes(error)
        .some(code => transientNetworkCodes.includes(code));
}

// Exponential backoff (1s, 2s, ...) plus up to 50% extra random jitter.
// Jitter is only ever added, so retries are never sooner than before.
function backoffMs(attempt, random) {
    const baseMs = 2 ** (attempt - 1) * 1000;

    return baseMs * (1 + random() * 0.5);
}

const fallbackRetryAfterSeconds = 3;

// All three HTTP-date formats in RFC 9110 begin with a day name. Requiring one
// stops lenient Date.parse() from treating values such as "-5" or "5" as dates.
const httpDatePattern = /^(Mon|Tue|Wed|Thu|Fri|Sat|Sun)/i;

// Returns the delay in seconds requested by a Retry-After header.
// Numeric values keep the original rules (finite and not negative). HTTP-date
// values are converted relative to now(); past dates mean "retry now".
// Missing, blank, negative or unparseable values fall back to 3 seconds.
function parseRetryAfterSeconds(retryAfter, now) {
    if (retryAfter === null || retryAfter.trim() === "") {
        return fallbackRetryAfterSeconds;
    }

    const value = retryAfter.trim();
    const seconds = Number(value);

    if (!Number.isNaN(seconds)) {
        return Number.isFinite(seconds) && seconds >= 0
            ? seconds
            : fallbackRetryAfterSeconds;
    }

    if (httpDatePattern.test(value)) {
        const dateMs = Date.parse(value);

        if (Number.isFinite(dateMs)) {
            return Math.max(0, (dateMs - now()) / 1000);
        }
    }

    return fallbackRetryAfterSeconds;
}

// Cancels an unread response body so its connection can be released.
// Cleanup must never mask the real outcome, so failures are ignored.
async function discardBody(response) {
    if (!response.body || response.bodyUsed) {
        return;
    }

    try {
        await response.body.cancel();
    } catch {
        // Ignore: the body is unusable either way.
    }
}

// URL safe for error messages: drops credentials, query string and fragment.
function redactUrl(url) {
    try {
        const parsed = new URL(url);

        return parsed.origin + parsed.pathname;
    } catch {
        return "<invalid URL>";
    }
}

// Malformed JSON in a complete response is deterministic (proxy error page,
// wrong endpoint), so it is not retried. Truncated bodies fail while reading,
// before parsing, and are retried by the network/timeout policy instead.
function parseJson(text, url) {
    try {
        return JSON.parse(text);
    } catch (error) {
        throw new Error(`Invalid JSON response from ${redactUrl(url)}`, {
            cause: error
        });
    }
}

function formatSeconds(ms) {
    return (ms / 1000).toFixed(2);
}

// Options exist for configuration and deterministic testing; every default
// matches the production policy. Callers normally pass only the URL.
// Out of scope: Retry-After on HTTP 503 is not honored; 503 uses backoff.
async function fetchData(url, options = {}) {
    const {
        timeoutMs = 5000,
        maxRetryAfterSeconds = 30,
        sleep: wait = sleep,
        random = Math.random,
        now = Date.now
    } = options;

    const maxAttempts = 3;
    const retryableStatuses = [500, 502, 503, 504];

    for (let attempt = 1; attempt <= maxAttempts; attempt++) {
        console.log("Attempt:", attempt);

        let response;
        let text;

        try {
            // One timeout budget covers the headers and the body of this attempt.
            response = await fetch(url, {
                signal: AbortSignal.timeout(timeoutMs)
            });

            console.log("Status code:", response.status);

            if (response.ok) {
                text = await response.text();
            }

        } catch (error) {

            if (error.name === "TimeoutError") {
                console.log("Request timed out.");

                if (attempt === maxAttempts) {
                    throw new Error("Maximum timeout attempts reached");
                }

                const delayMs = backoffMs(attempt, random);

                console.log(`Retrying in ${formatSeconds(delayMs)} seconds...`);

                await wait(delayMs);

                continue;
            }

            if (isTransientNetworkError(error)) {
                console.log("Network error:", getNetworkErrorCodes(error).join(", "));

                if (attempt === maxAttempts) {
                    throw new Error("Maximum network failure attempts reached", {
                        cause: error
                    });
                }

                const delayMs = backoffMs(attempt, random);

                console.log(`Retrying in ${formatSeconds(delayMs)} seconds...`);

                await wait(delayMs);

                continue;
            }

            throw error;
        }

        if (response.ok) {
            return parseJson(text, url);
        }

        // Every non-OK path below either retries or fails, and none of them
        // reads the body, so release it first (including on the final attempt).
        await discardBody(response);

        if (response.status === 429) {
            console.log("Rate limit reached.");

            if (attempt === maxAttempts) {
                throw new Error("Maximum rate limit attempts reached");
            }

            const waitSeconds = parseRetryAfterSeconds(
                response.headers.get("Retry-After"),
                now
            );

            if (waitSeconds > maxRetryAfterSeconds) {
                const error = new Error(
                    `Retry-After of ${Math.ceil(waitSeconds)}s exceeds maximum of ${maxRetryAfterSeconds}s`
                );

                // Lets a caller or scheduler defer the request instead.
                error.retryAfterSeconds = waitSeconds;

                throw error;
            }

            console.log(`Retrying in ${formatSeconds(waitSeconds * 1000)} seconds...`);

            await wait(waitSeconds * 1000);

            continue;
        }

        if (retryableStatuses.includes(response.status)) {
            if (attempt === maxAttempts) {
                throw new Error("Maximum attempts reached");
            }

            const delayMs = backoffMs(attempt, random);

            console.log(`Retrying in ${formatSeconds(delayMs)} seconds...`);

            await wait(delayMs);

            continue;
        }

        throw new Error(`HTTP error: ${response.status}`);
    }
}

module.exports = { fetchData };
