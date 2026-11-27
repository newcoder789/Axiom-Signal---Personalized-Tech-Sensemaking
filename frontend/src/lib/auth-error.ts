export class AuthError extends Error {
    readonly status = 401;

    constructor(message = "unauthenticated") {
        super(message);
        this.name = "AuthError";
    }
}
