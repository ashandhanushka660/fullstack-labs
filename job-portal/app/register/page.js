"use client";

import { useState } from "react";

const initialForm = {
    name: "",
    email: "",
    password: "",
    city: "Colombo"
};

export default function RegisterPage() {
    const [form, setForm] = useState(initialForm);
    const [errors, setErrors] = useState({});
    const [message, setMessage] = useState("");
    const [sending, setSending] = useState(false);

    function handleChange(e) {
        const { name, value } = e.target;

        setForm({
            ...form,
            [name]: value
        });
    }

    function validate() {
        const errs = {};

        if (!form.name.trim()) {
            errs.name = "Name is required.";
        }

        if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) {
            errs.email = "Enter a valid email address.";
        }

        if (form.password.length < 6) {
            errs.password = "Password must be at least 6 characters.";
        }

        return errs;
    }

    async function handleSubmit(e) {
        e.preventDefault();

        const validationErrors = validate();

        if (Object.keys(validationErrors).length > 0) {
            setErrors(validationErrors);
            setMessage("");
            return;
        }

        setErrors({});
        setSending(true);
        setMessage("");

        try {
            const response = await fetch(
                process.env.NEXT_PUBLIC_API_URL + "/users",
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify(form)
                }
            );

            if (!response.ok) {
                throw new Error("Registration request failed.");
            }

            const data = await response.json();

            setMessage(
                `Registration successful! Assigned User ID: ${data.id}`
            );

            setForm(initialForm);
        } catch (error) {
            setMessage("Failed to submit registration. Please try again.");
        } finally {
            setSending(false);
        }
    }

    return (
        <div>
            <h2>Register Account</h2>

            <form onSubmit={handleSubmit} className="form-container">
                <div className="form-group">
                    <label htmlFor="name">Full Name</label>
                    <input
                        id="name"
                        name="name"
                        placeholder="Enter your name"
                        value={form.name}
                        onChange={handleChange}
                    />
                    {errors.name && (
                        <p className="error">{errors.name}</p>
                    )}
                </div>

                <div className="form-group">
                    <label htmlFor="email">Email</label>
                    <input
                        id="email"
                        type="email"
                        name="email"
                        placeholder="Enter your email"
                        value={form.email}
                        onChange={handleChange}
                    />
                    {errors.email && (
                        <p className="error">{errors.email}</p>
                    )}
                </div>

                <div className="form-group">
                    <label htmlFor="password">Password</label>
                    <input
                        id="password"
                        type="password"
                        name="password"
                        placeholder="Enter password"
                        value={form.password}
                        onChange={handleChange}
                    />
                    {errors.password && (
                        <p className="error">{errors.password}</p>
                    )}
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
                    </select>
                </div>

                <button type="submit" disabled={sending}>
                    {sending ? "Sending..." : "Register"}
                </button>
            </form>

            {message && (
                <p className="success-message">{message}</p>
            )}

            <h3>Live Form State Preview</h3>

            <pre className="json-preview">
                {JSON.stringify(form, null, 2)}
            </pre>
        </div>
    );
}
