"use client";

import { useState } from "react";

const initialJob = {
    title: "",
    company: "",
    city: "Colombo",
    salary: "",
    type: "full-time",
    remote: false,
    description: ""
};

export default function PostJobPage() {
    const [form, setForm] = useState(initialJob);
    const [errors, setErrors] = useState({});
    const [submittedId, setSubmittedId] = useState(null);
    const [sending, setSending] = useState(false);
    const [message, setMessage] = useState("");

    function handleChange(e) {
        const { name, value, type, checked } = e.target;

        setForm({
            ...form,
            [name]: type === "checkbox" ? checked : value
        });
    }

    function validate() {
        const errs = {};

        if (!form.title.trim()) {
            errs.title = "Job title is required.";
        }

        if (!form.company.trim()) {
            errs.company = "Company name is required.";
        }

        if (!form.salary || Number(form.salary) <= 0) {
            errs.salary = "Salary must be greater than 0.";
        }

        if (form.description.trim().length < 20) {
            errs.description = "Description must be at least 20 characters.";
        }

        return errs;
    }

    async function handleSubmit(e) {
        e.preventDefault();

        const validationErrors = validate();

        if (Object.keys(validationErrors).length > 0) {
            setErrors(validationErrors);
            setSubmittedId(null);
            setMessage("");
            return;
        }

        setErrors({});
        setSending(true);
        setSubmittedId(null);
        setMessage("");

        try {
            const response = await fetch(
                process.env.NEXT_PUBLIC_API_URL + "/posts",
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify(form)
                }
            );

            if (!response.ok) {
                throw new Error("Job submission failed.");
            }

            const data = await response.json();

            setSubmittedId(data.id);
            setMessage("Job submitted successfully!");
            setForm(initialJob);
        } catch (error) {
            setMessage("Failed to submit job. Please try again.");
        } finally {
            setSending(false);
        }
    }

    return (
        <div>
            <h2>Post a New Vacancy</h2>

            <form onSubmit={handleSubmit} className="form-container">
                <div className="form-group">
                    <label htmlFor="title">Job Title</label>
                    <input
                        id="title"
                        name="title"
                        value={form.title}
                        onChange={handleChange}
                    />
                    {errors.title && <p className="error">{errors.title}</p>}
                </div>

                <div className="form-group">
                    <label htmlFor="company">Company Name</label>
                    <input
                        id="company"
                        name="company"
                        value={form.company}
                        onChange={handleChange}
                    />
                    {errors.company && <p className="error">{errors.company}</p>}
                </div>

                <div className="form-group">
                    <label htmlFor="city">City</label>
                    <select
                        id="city"
                        name="city"
                        value={form.city}
                        onChange={handleChange}
                    >
                        <option value="Colombo">Colombo</option>
                        <option value="Kandy">Kandy</option>
                        <option value="Galle">Galle</option>
                        <option value="Jaffna">Jaffna</option>
                    </select>
                </div>

                <div className="form-group">
                    <label htmlFor="salary">Monthly Salary (LKR)</label>
                    <input
                        id="salary"
                        type="number"
                        name="salary"
                        min="1"
                        value={form.salary}
                        onChange={handleChange}
                    />
                    {errors.salary && <p className="error">{errors.salary}</p>}
                </div>

                <div className="form-group">
                    <label>Employment Type</label>

                    <label>
                        <input
                            type="radio"
                            name="type"
                            value="full-time"
                            checked={form.type === "full-time"}
                            onChange={handleChange}
                        />
                        Full-time
                    </label>

                    <label>
                        <input
                            type="radio"
                            name="type"
                            value="part-time"
                            checked={form.type === "part-time"}
                            onChange={handleChange}
                        />
                        Part-time
                    </label>

                    <label>
                        <input
                            type="radio"
                            name="type"
                            value="intern"
                            checked={form.type === "intern"}
                            onChange={handleChange}
                        />
                        Intern
                    </label>
                </div>

                <div className="form-group">
                    <label>
                        <input
                            type="checkbox"
                            name="remote"
                            checked={form.remote}
                            onChange={handleChange}
                        />
                        Remote Position
                    </label>
                </div>

                <div className="form-group">
                    <label htmlFor="description">Job Description</label>
                    <textarea
                        id="description"
                        name="description"
                        rows="5"
                        value={form.description}
                        onChange={handleChange}
                    />
                    {errors.description && (
                        <p className="error">{errors.description}</p>
                    )}
                </div>

                <button type="submit" disabled={sending}>
                    {sending ? "Submitting Job..." : "Post Job"}
                </button>
            </form>

            {message && (
                <p className={submittedId ? "success-message" : "error"}>
                    {message}
                </p>
            )}

            {submittedId && (
                <div className="success-box">
                    Vacancy published with ID: <strong>{submittedId}</strong>
                </div>
            )}
        </div>
    );
}
