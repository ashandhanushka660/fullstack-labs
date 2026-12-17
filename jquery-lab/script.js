
$(document).ready(function () {

    // =====================================
    // TASK 1: TO-DO LIST
    // =====================================

    let currentFilter = "all";

    // Add a new task
    function addTask() {

        const taskValue = $("#taskInput").val().trim();

        // Validate empty input
        if (taskValue === "") {
            $("#todoError").text("Please enter a task.");
            $("#taskInput").trigger("focus");
            return;
        }

        // Clear error message
        $("#todoError").text("");

        // Create task elements safely using text()
        const taskItem = $("<li>").addClass("task-item");

        const taskText = $("<span>")
            .addClass("task-text")
            .text(taskValue);

        const deleteButton = $("<button>")
            .attr("type", "button")
            .addClass("delete-btn")
            .text("Delete");

        // Add elements to the task item
        taskItem.append(taskText, deleteButton);

        // Add task to the list
        $("#taskList").append(taskItem);

        // Clear input field
        $("#taskInput").val("").trigger("focus");

        // Update counter and filter display
        updateTaskCounter();
        applyFilter();
    }

    // Add task button click
    $("#addBtn").on("click", function () {
        addTask();
    });

    // Add task using Enter key
    $("#taskInput").on("keydown", function (event) {
        if (event.key === "Enter") {
            event.preventDefault();
            addTask();
        }
    });

    // Clear error when user starts typing
    $("#taskInput").on("input", function () {
        $("#todoError").text("");
    });


    // =====================================
    // MARK TASK AS COMPLETED
    // =====================================

    // Event delegation for task text
    $("#taskList").on("click", ".task-text", function () {

        $(this).closest(".task-item").toggleClass("completed");

        updateTaskCounter();
        applyFilter();
    });


    // =====================================
    // DELETE TASK
    // =====================================

    // Event delegation for dynamically created buttons
    $("#taskList").on("click", ".delete-btn", function () {

        $(this).closest(".task-item").remove();

        updateTaskCounter();
        applyFilter();
    });


    // =====================================
    // TASK COUNTER
    // =====================================

    function updateTaskCounter() {

        const totalTasks = $("#taskList .task-item").length;

        const completedTasks = $("#taskList .task-item.completed").length;

        const remainingTasks = totalTasks - completedTasks;

        const label = remainingTasks === 1
            ? "task remaining"
            : "tasks remaining";

        $("#tasksLeft").text(remainingTasks + " " + label);
    }


    // =====================================
    // TASK 2: FILTER TASKS
    // =====================================

    function applyFilter() {

        $("#taskList .task-item").each(function () {

            const isCompleted = $(this).hasClass("completed");

            if (currentFilter === "all") {
                $(this).show();
            } else if (currentFilter === "active") {
                $(this).toggle(!isCompleted);
            } else if (currentFilter === "completed") {
                $(this).toggle(isCompleted);
            }

        });

        // Display message when no tasks exist
        const visibleTasks = $("#taskList .task-item:visible").length;

        $("#taskList .empty-message").remove();

        if (visibleTasks === 0) {

            let message = "No tasks available.";

            if (currentFilter === "active") {
                message = "No active tasks.";
            } else if (currentFilter === "completed") {
                message = "No completed tasks.";
            }

            $("<li>")
                .addClass("empty-message")
                .text(message)
                .appendTo("#taskList");
        }
    }


    // Filter: All
    $("#btnAll").on("click", function () {

        currentFilter = "all";

        $(this).addClass("active")
            .siblings(".btn-filter")
            .removeClass("active");

        applyFilter();
    });


    // Filter: Active
    $("#btnActive").on("click", function () {

        currentFilter = "active";

        $(this).addClass("active")
            .siblings(".btn-filter")
            .removeClass("active");

        applyFilter();
    });


    // Filter: Completed
    $("#btnCompleted").on("click", function () {

        currentFilter = "completed";

        $(this).addClass("active")
            .siblings(".btn-filter")
            .removeClass("active");

        applyFilter();
    });


    // =====================================
    // TASK 3: FAQ ACCORDION
    // =====================================

    $(".faq-q").on("click", function () {

        const question = $(this);
        const answer = question.next(".faq-a");
        const isOpening = !answer.is(":visible");

        // Close other answers
        $(".faq-a").not(answer).slideUp(250);

        // Reset other question icons and accessibility state
        $(".faq-q").not(question)
            .attr("aria-expanded", "false")
            .find(".faq-icon")
            .text("+");

        // Toggle selected answer
        answer.slideToggle(250);

        // Update selected question state
        question.attr("aria-expanded", String(isOpening));

        question.find(".faq-icon")
            .text(isOpening ? "−" : "+");

    });


    // =====================================
    // INITIAL PAGE SETUP
    // =====================================

    updateTaskCounter();
    applyFilter();

});
