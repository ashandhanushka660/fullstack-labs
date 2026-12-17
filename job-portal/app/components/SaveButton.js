"use client";

import { useState } from "react";

export default function SaveButton({ jobTitle, onToggleSave }) {
    const [saved, setSaved] = useState(false);

    function handleClick() {
        const nextSavedState = !saved;

        setSaved(nextSavedState);

        if (onToggleSave) {
            onToggleSave(nextSavedState);
        }

        console.log(
            (nextSavedState ? "Saved " : "Removed ") + jobTitle
        );
    }

    return (
        <button
            onClick={handleClick}
            className={saved ? "saved" : ""}
        >
            {saved ? "★ Saved" : "☆ Save"}
        </button>
    );
}
