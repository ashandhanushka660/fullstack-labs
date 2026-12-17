"use client";

import { useState } from "react";
import Link from "next/link";
import SaveButton from "./SaveButton";

export default function JobCard({
    id,
    title,
    company,
    salary,
    remote,
    description,
    onToggleSave
}) {
    const [showDetails, setShowDetails] = useState(false);

    return (
        <div className="card">
            <h3>
                <Link href={"/jobs/" + id}>
                    {title}
                </Link>

                {remote && (
                    <span className="badge">Remote</span>
                )}
            </h3>

            <p>
                {company} · Rs. {salary.toLocaleString()}
            </p>

            <button
                onClick={() => setShowDetails(!showDetails)}
            >
                {showDetails ? "Hide details" : "Show details"}
            </button>

            {showDetails && (
                <p>{description || "No additional details available."}</p>
            )}

            <div>
                <SaveButton
                    jobTitle={title}
                    onToggleSave={onToggleSave}
                />
            </div>
        </div>
    );
}
