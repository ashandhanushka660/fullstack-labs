"use client";

import { useState, useEffect } from "react";

export default function JobSearchPage() {
    const [jobs, setJobs] = useState([]);
    const [query, setQuery] = useState("");
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    useEffect(() => {
        async function fetchJobs() {
            try {
                const response = await fetch(
                    process.env.NEXT_PUBLIC_API_URL + "/posts"
                );

                if (!response.ok) {
                    throw new Error("Failed to fetch jobs.");
                }

                const data = await response.json();
                setJobs(data.slice(0, 20));
            } catch (err) {
                setError("Unable to load job listings.");
            } finally {
                setLoading(false);
            }
        }

        fetchJobs();
    }, []);

    const filteredJobs = jobs.filter((job) =>
        job.title.toLowerCase().includes(query.toLowerCase())
    );

    return (
        <div>
            <h2>Live Job Search</h2>

            <input
                className="search-input"
                type="text"
                placeholder="Type to filter jobs..."
                value={query}
                onChange={(e) => setQuery(e.target.value)}
            />

            {loading && <p>Loading jobs...</p>}

            {error && <p className="error">{error}</p>}

            {!loading && !error && (
                <div>
                    <p>
                        <strong>{filteredJobs.length}</strong> jobs matching search
                    </p>

                    {filteredJobs.map((job) => (
                        <div key={job.id} className="card">
                            <h3>{job.title}</h3>
                            <p>{job.body}</p>
                        </div>
                    ))}

                    {filteredJobs.length === 0 && (
                        <p>No matching jobs found.</p>
                    )}
                </div>
            )}
        </div>
    );
}
