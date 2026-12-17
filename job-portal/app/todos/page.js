"use client";

import { useState, useEffect } from "react";

export default function TodosPage() {
    const [todos, setTodos] = useState([]);
    const [filter, setFilter] = useState("all");
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    useEffect(() => {
        async function fetchTodos() {
            try {
                const response = await fetch(
                    "https://jsonplaceholder.typicode.com/todos"
                );

                if (!response.ok) {
                    throw new Error("Failed to fetch todos.");
                }

                const data = await response.json();
                setTodos(data.slice(0, 30));
            } catch (err) {
                setError(err.message);
            } finally {
                setLoading(false);
            }
        }

        fetchTodos();
    }, []);

    const visibleTodos = todos.filter((todo) => {
        if (filter === "completed") return todo.completed;
        if (filter === "active") return !todo.completed;
        return true;
    });

    return (
        <div>
            <h2>Task List</h2>

            <div className="filter-buttons">
                <button
                    onClick={() => setFilter("all")}
                    disabled={filter === "all"}
                >
                    All
                </button>

                <button
                    onClick={() => setFilter("completed")}
                    disabled={filter === "completed"}
                >
                    Completed
                </button>

                <button
                    onClick={() => setFilter("active")}
                    disabled={filter === "active"}
                >
                    Not Completed
                </button>
            </div>

            {loading && <p>Loading tasks...</p>}

            {error && <p className="error">Error: {error}</p>}

            {!loading && !error && (
                <div>
                    <p>
                        Showing <strong>{visibleTodos.length}</strong> tasks
                    </p>

                    {visibleTodos.map((todo) => (
                        <div key={todo.id} className="card">
                            <span className={todo.completed ? "todo-completed" : ""}>
                                {todo.completed ? "✓ " : "○ "}
                                {todo.title}
                            </span>
                        </div>
                    ))}
                </div>
            )}
        </div>
    );
}
