export module wam_coroutine_context;

// ===== Imports =====
import std;
import boost.multi_index_container;
import boost.multi_index/ordered_index;
import boost.multi_index/hashed_index;
import boost.multi_index/identity;
import boost.multi_index/tag;
import boost.graph.adjacent_vertices;
import boost.graph.adjacency_list;
import stage2.metaclasses.kotlin_concurrency;  // Existing primitives

// ===== Enums =====
export enum CoroutineStatus : i32 {
    active = 0,
    suspended = 1,
    completed = 2,
    cancelling = 3,
    shared = 4
};

export enum CoroutineContextKey : string {
    JobKey = "Job",
    DispatcherKey = "Dispatcher",
    CoroutineNameKey = "CoroutineName",
    CollectorKey = "Collector"
};

// ===== Core Types =====
// Throwable for exceptions
export type Throwable : @value type = {
    message : string = "";
    cause : optional<Throwable> = nullopt;
    operator=: (out this, msg: string, cause: optional<Throwable>) = {
        message = msg;
        this.cause = cause;
    };
    to_string : (this) -> string = {
        return "Throwable(message='(message)$', cause='(cause ? cause.to_string() : \"none\")$')";
    };
};

// Element interface
export type Element : @interface type = {
    key : (this) -> CoroutineContextKey;
    plus : (this, other: Element) -> Element;
};

// Job element
export type Job : @value Element = {
    id : string = std::uuid_random_generator()();
    status : CoroutineStatus = CoroutineStatus::active;
    children : vector<shared_ptr<Job>> = {};
    parent : weak_ptr<Job> = {};
    children_status : vector<CoroutineStatus> = {};
    completion_callbacks : vector<function<void(Job)>> = {};

    key : (this) -> CoroutineContextKey override = {
        return CoroutineContextKey::JobKey;
    };

    invoke_on_completion : (inout this, callback: function<void(Job)>) = {
        if status == CoroutineStatus::completed {
            callback(*this);
        } else {
            completion_callbacks.push_back(callback);
        }
    };

    cancel : (inout this, cause: optional<Throwable>) = {
        if status != CoroutineStatus::completed {
            status = CoroutineStatus::cancelling;
            // Propagate to children
            for child in children {
                child.lock().cancel(cause);
            }
            // Invoke callbacks
            for cb in completion_callbacks {
                cb(*this);
            }
            completion_callbacks.clear();
            status = CoroutineStatus::completed;
        }
    };

    join : (this) -> awaitable<void> = {
        // co_await until completed
        while status != CoroutineStatus::completed {
            co_await suspend();
        }
    };

    plus : (this, other: Element) -> Element override = {
        if other.key() == CoroutineContextKey::JobKey {
            // Merge jobs if compatible
            return *this;  // Simplified
        }
        return other;
    };
};

// CoroutineDispatcher abstract
export type CoroutineDispatcher : @interface Element = {
    key : (this) -> CoroutineContextKey override = {
        return CoroutineContextKey::DispatcherKey;
    };
    dispatch : (this, context: CoroutineContext, block: function<void()>) -> void;
};

// Default dispatcher (thread pool)
export type DefaultDispatcher : @value CoroutineDispatcher = {
    pool : thread_pool = {};  // Assume thread_pool type

    dispatch : (this, context: CoroutineContext, block: function<void()>) -> void override = {
        pool.submit([context, block] {
            block();
        });
    };

    plus : (this, other: Element) -> Element override = {
        return *this;
    };
};

// CoroutineName
export type CoroutineName : @value Element = {
    name : string = "";

    key : (this) -> CoroutineContextKey override = {
        return CoroutineContextKey::CoroutineNameKey;
    };

    operator=: (out this, n: string) = { name = n; };

    plus : (this, other: Element) -> Element override = {
        if other.key() == CoroutineContextKey::CoroutineNameKey {
            return other;
        }
        return *this;
    };
};

// Collector for aggregation
export type Collector : @value Element = {
    completed_count : i32 = 0;
    total_children : i32 = 0;
    status : CoroutineStatus = CoroutineStatus::active;

    key : (this) -> CoroutineContextKey override = {
        return CoroutineContextKey::CollectorKey;
    };

    update_child_status : (inout this, child_status: CoroutineStatus) = {
        if child_status == CoroutineStatus::completed {
            completed_count += 1;
        }
        if completed_count == total_children {
            status = CoroutineStatus::completed;
        }
    };

    propagate_cancel : (inout this) = {
        status = CoroutineStatus::cancelling;
    };

    plus : (this, other: Element) -> Element override = {
        return *this;  // Shared collector
    };
};

// CoroutineContext
export type CoroutineContext : @value type = {
    elements : unordered_map<CoroutineContextKey, shared_ptr<Element>> = {};
    journal : CoroutineJournal = {};  // Defined below
    graph : boost::adjacency_list<boost::vecS, boost::vecS, boost::directedS> = {};  // For graph collection of relations

    key : (this) -> string = {  // Unique key for context
        return std::to_string(reinterpret_cast<uintptr_t>(this));
    };

    operator+: (this, other: CoroutineContext) -> CoroutineContext = {
        CoroutineContext result = *this;
        for pair in other.elements {
            result.elements[pair.first] = pair.second;
        }
        return result;
    };

    get : <T: Element> (this, key: CoroutineContextKey) -> optional<shared_ptr<T>> = {
        if elements.contains(key) {
            return elements[key] as shared_ptr<T>;
        }
        return nullopt;
    };

    plus : (this, element: Element) -> CoroutineContext = {
        CoroutineContext result = *this;
        result.elements[element.key()] = make_shared<typeof(element)>(element);
        return result;
    };
};

// ===== Journaling with Boost.MultiIndex =====
export struct CoroutineState {
    id : string;
    parent_key : string;
    status : CoroutineStatus;
    element_type : CoroutineContextKey;
    graph_node : size_t = 0;  // For graph integration
};

namespace mi {
    struct IdTag {};
    struct ParentKeyTag {};
    struct StatusTag {};
    struct ElementTag {};
}

export type CoroutineJournal : @value type = {
    using MultiIndex = boost::multi_index::multi_index_container<
        CoroutineState,
        boost::multi_index::indexed_by<
            boost::multi_index::ordered_unique<boost::multi_index::tag<mi::IdTag>, &CoroutineState::id>,
            boost::multi_index::hashed_non_unique<boost::multi_index::tag<mi::ParentKeyTag>, &CoroutineState::parent_key>,
            boost::multi_index::hashed_non_unique<boost::multi_index::tag<mi::StatusTag>, &CoroutineState::status>,
            boost::multi_index::hashed_non_unique<boost::multi_index::tag<mi::ElementTag>, &CoroutineState::element_type>
        >
    >;

    journal : MultiIndex = {};
    graph : boost::adjacency_list<boost::vecS, boost::vecS, boost::directedS> = {};  // Graph for relations

    insert_state : (inout this, state: CoroutineState) = {
        journal.insert(state);
        // Add to graph: parent -> child
        add_edge(state.parent_key, state.id, graph);
    };

    find_by_parent : (this, parent_key: string) -> auto = {
        return journal.get<mi::ParentKeyTag>().equal_range(parent_key);
    };

    update_status : (inout this, id: string, new_status: CoroutineStatus) = {
        auto& id_index = journal.get<mi::IdTag>();
        auto it = id_index.find(id);
        if it != id_index.end() {
            id_index.modify(it, [new_status](CoroutineState& s) { s.status = new_status; });
        }
    };

    get_siblings : (this, parent_key: string) -> vector<CoroutineState> = {
        vector<CoroutineState> siblings;
        auto range = find_by_parent(parent_key);
        for it = range.first; it != range.second; ++it {
            siblings.push_back(*it);
        }
        return siblings;
    };

    propagate_cancel : (inout this, parent_key: string) = {
        auto range = find_by_parent(parent_key);
        for it = range.first; it != range.second; ++it {
            update_status(it->id, CoroutineStatus::cancelling);
        }
    };
};

// ===== Propagation Rules (Pseudocode/EBNF) =====
// Parent inheritance: child_context = parent_context + new Job(id = gen_uuid(), parent = parent.job)
// Sibling sharing: siblings = get_siblings(parent_key); for s in siblings: s.elements[CollectorKey] = shared_collector
// Collector aggregation: if all children completed: collector.status = completed; invoke parent completion

// ===== Builders =====
export type CoroutineScope : @value type = {
    context : CoroutineContext;
    job : shared_ptr<Job>;

    launch : (this, block: suspend_function<void(CoroutineContext)>) -> shared_ptr<Job> = {
        auto child_job = make_shared<Job>();
        child_job.parent = job;
        job.children.push_back(child_job);
        auto child_ctx = context + *child_job;
        coroutine c = coroutine::create([block, child_ctx] { block(child_ctx); }, child_ctx);
        c.resume();
        context.journal.insert_state({child_job.id, context.key(), CoroutineStatus::active, CoroutineContextKey::JobKey});
        return child_job;
    };

    async : <T> (this, block: suspend_function<T(CoroutineContext)>) -> Deferred<T> = {
        auto deferred = Deferred<T>{};
        auto child_job = launch([block, &deferred, this] (ctx: CoroutineContext) {
            try {
                deferred.result = block(ctx);
                deferred.job.status = CoroutineStatus::completed;
            } catch (e: Throwable) {
                deferred.exception = e;
                deferred.job.cancel(e);
            }
        });
        deferred.job = child_job;
        return deferred;
    };

    coroutine_scope : <R> (this, block: suspend_function<R(CoroutineContext)>) -> R = {
        auto scope_job = make_shared<Job>();
        scope_job.parent = job;
        auto old_children = job.children;
        job.children.push_back(scope_job);
        auto result = block(context + *scope_job);
        // Wait for scope children
        scope_job.join();
        job.children = old_children;
        return result;
    };
};

export type Deferred<T> : @value type = {
    job : shared_ptr<Job>;
    result : optional<T> = nullopt;
    exception : optional<Throwable> = nullopt;

    await : co_await (this) -> T = {
        job.join();
        if exception {
            rethrow(exception.value());
        }
        return result.value();
    };
};

// ===== WAM Integration Hooks =====
export type suspend_function<T> : function<T(CoroutineContext)>;  // Alias for suspend blocks

// Suspend op for WAM
export function suspend_op (ctx: CoroutineContext) : void = {
    ctx.journal.update_status(ctx.key(), CoroutineStatus::suspended);
    // WAM trail push
    co_await current_coroutine.suspend();
};

// Resume op
export function resume_op (ctx: CoroutineContext) : void = {
    ctx.journal.update_status(ctx.key(), CoroutineStatus::active);
    // WAM backtrack
    current_coroutine.resume();
};

// ===== Test/Usage Example =====
export function demo_coroutine_context () : void = {
    auto dispatcher = make_shared<DefaultDispatcher>();
    auto root_job = make_shared<Job>();
    auto root_ctx = CoroutineContext{}.plus(*dispatcher).plus(*root_job);
    auto scope = CoroutineScope{root_ctx, root_job};

    auto child_job = scope.launch([](ctx: CoroutineContext) {
        std::cout << "Child coroutine running with context: " << ctx.key() << "\n";
        suspend_op(ctx);
        std::cout << "Resumed\n";
    });

    // Wait
    child_job.join();
    std::cout << "Demo complete\n";
};