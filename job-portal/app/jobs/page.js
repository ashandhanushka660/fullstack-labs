"use client";

import { useState, useEffect } from "react";
import JobCard from "../components/JobCard";

export default function JobsPage() {
    const [jobs, setJobs] = useState([]);
    const [savedCount, setSavedCount] = useState(0);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    useEffect(() => {
        async function fetchJobs() {
            try {
                const response = await fetch("/api/jobs");

                if (!response.ok) {
                    throw new Error("Failed to fetch jobs");
                }

                const data = await response.json();
                setJobs(data);
            } catch (err) {
                setError(err.message);
            } finally {
                setLoading(false);
            }
        }

        fetchJobs();
    }, []);

    function handleToggleSave(isSaved) {
        setSavedCount((previous) =>
            isSaved ? previous + 1 : previous - 1
        );
    }

    if (loading) {
        return <p>Loading jobs...</p>;
    }

    if (error) {
        return <p>Error: {error}</p>;
    }

    return (
        <div>
            <h2>Available Jobs ({jobs.length})</h2>

            <p className="saved-counter">
                Saved Jobs: {savedCount}
            </p>

            {jobs.map((job) => (
                <JobCard
                    key={job.id}
                    {...job}
                    onToggleSave={handleToggleSave}
                />
            ))}
        </div>
    );
}
