export default async function UsersPage() {
    let users = [];
    let error = "";

    try {
        const response = await fetch(
            process.env.NEXT_PUBLIC_API_URL + "/users",
            { cache: "no-store" }
        );

        if (!response.ok) {
            throw new Error("Unable to fetch employer records.");
        }

        users = await response.json();
    } catch (err) {
        error = "Could not load employers. Please try again later.";
    }

    return (
        <div>
            <h2>Registered Employers ({users.length})</h2>

            {error && <p className="error">{error}</p>}

            {!error && users.map((user) => (
                <div key={user.id} className="card">
                    <h3>{user.name}</h3>
                    <p>{user.email} · {user.company?.name}</p>
                    <p>Location: {user.address?.city}</p>
                </div>
            ))}
        </div>
    );
}
