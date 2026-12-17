"use client";

import { useState } from "react";
import JobCard from "../components/JobCard";

const jobs = [
    {
        id: 1,
        title: "Web Developer",
        company: "ABC Tech",
        salary: 120000,
        remote: true,
        description: "Build modern web applications using Next.js and Node.js."
    },
    {
        id: 2,
        title: "QA Engineer",
        company: "XYZ Soft",
        salary: 95000,
        remote: false,
        description: "Perform automated and manual software testing."
    },
    {
        id: 3,
        title: "UI Designer",
        company: "Pixel Co",
        salary: 85000,
        remote: true,
        description: "Design responsive user interfaces and prototypes."
    },
    {
        id: 4,
        title: "DevOps Specialist",
        company: "Cloud Ops",
        salary: 180000,
        remote: false,
        description: "Manage CI/CD pipelines and cloud infrastructure."
    },
    {
        id: 5,
        title: "Frontend Engineer",
        company: "Web Craft",
        salary: 150000,
        remote: true,
        description: "Develop frontend applications using React."
    },
    {
        id: 6,
        title: "Data Analyst",
        company: "Data Corp",
        salary: 110000,
        remote: false,
        description: "Analyse datasets and prepare business reports."
    }
];

export default function JobsPage() {
    const [savedCount, setSavedCount] = useState(0);

    function handleToggleSave(isSaved) {
        setSavedCount((previous) =>
            isSaved ? previous + 1 : previous - 1
        );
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
