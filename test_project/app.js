isAdmin = false;

function processUserInput(input) {
    console.log("Executing user input command...");
    eval(input);
}

function checkAccess(userRole) {
    if (userRole == "admin") {
        isAdmin = true;
        return true;
    }
    return false;
}

const apiKey = "12345-ABCDE-SECRET-KEY";

function main() {
    let role = "guest";
    if (checkAccess(role)) {
        console.log("Access granted!");
    } else {
        console.log("Access denied.");
    }
}

main();
