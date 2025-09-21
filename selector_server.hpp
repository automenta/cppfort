#ifndef SELECTOR_SERVER_HPP
#define SELECTOR_SERVER_HPP

#include <iostream>
#include <functional>
#include <unordered_map>
#include <vector>
#include <memory>
#include <sys/event.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <cstring>
#include <mutex>
#include <atomic>
#include <any>
#include <expected>
#include <format>
#include <cstddef>
#include <span>
#include <print>
#include <span>
#include <string_view>

namespace selector {

// C++23 Result type for better error handling
template<typename T>
using Result = std::expected<T, std::string>;

// C++23 Socket operation result
using SocketResult = Result<int>;
using VoidResult = Result<void>;
using SizeResult = Result<size_t>;

// C++23 Socket buffer management
class SocketBuffer {
private:
    std::vector<std::byte> buffer_;
    size_t read_pos_{0};
    size_t write_pos_{0};

public:
    explicit SocketBuffer(size_t capacity = 4096) : buffer_(capacity) {}

    // Get readable span
    std::span<std::byte> readable() {
        return std::span<std::byte>(buffer_.data() + read_pos_, write_pos_ - read_pos_);
    }

    // Get writable span
    std::span<std::byte> writable() {
        return std::span<std::byte>(buffer_.data() + write_pos_, buffer_.size() - write_pos_);
    }

    // Advance read position
    void consume(size_t bytes) {
        read_pos_ += bytes;
        if (read_pos_ >= write_pos_) {
            read_pos_ = write_pos_ = 0; // Reset buffer
        }
    }

    // Advance write position
    void commit(size_t bytes) {
        write_pos_ += bytes;
    }

    // Clear buffer
    void clear() {
        read_pos_ = write_pos_ = 0;
    }

    // Check if empty
    bool empty() const { return read_pos_ == write_pos_; }

    // Get available space
    size_t available() const { return buffer_.size() - write_pos_; }

    // Ensure capacity
    void ensure_capacity(size_t needed) {
        if (available() < needed) {
            buffer_.resize(buffer_.size() + needed);
        }
    }
};

// C++23 Enhanced socket operations with better error handling
class SocketOps {
public:
    // Create socket with error handling
    static SocketResult create_socket(int domain = AF_INET, int type = SOCK_STREAM, int protocol = 0) {
        int fd = socket(domain, type, protocol);
        if (fd == -1) {
            return std::unexpected(std::string("Failed to create socket: ") + strerror(errno));
        }
        return fd;
    }

    // Set non-blocking with error handling
    static VoidResult set_nonblocking(int fd) {
        int flags = fcntl(fd, F_GETFL, 0);
        if (flags == -1) {
            return std::unexpected(std::string("Failed to get socket flags: ") + strerror(errno));
        }
        if (fcntl(fd, F_SETFL, flags | O_NONBLOCK) == -1) {
            return std::unexpected(std::string("Failed to set non-blocking: ") + strerror(errno));
        }
        return {};
    }

    // Enhanced read with buffer management
    static SizeResult read_buffered(int fd, SocketBuffer& buffer) {
        auto writable = buffer.writable();
        if (writable.empty()) {
            buffer.ensure_capacity(1024); // Grow buffer if needed
            writable = buffer.writable();
        }

        ssize_t bytes_read = read(fd, writable.data(), writable.size());
        if (bytes_read == -1) {
            if (errno == EAGAIN || errno == EWOULDBLOCK) {
                return 0; // Would block, no data available
            }
            return std::unexpected(std::string("Read failed: ") + strerror(errno));
        }
        if (bytes_read == 0) {
            return std::unexpected("Connection closed by peer");
        }

        buffer.commit(bytes_read);
        return static_cast<size_t>(bytes_read);
    }

    // Enhanced write with buffer management
    static SizeResult write_buffered(int fd, SocketBuffer& buffer) {
        auto readable = buffer.readable();
        if (readable.empty()) {
            return 0; // Nothing to write
        }

        ssize_t bytes_written = write(fd, readable.data(), readable.size());
        if (bytes_written == -1) {
            if (errno == EAGAIN || errno == EWOULDBLOCK) {
                return 0; // Would block
            }
            return std::unexpected(std::string("Write failed: ") + strerror(errno));
        }

        buffer.consume(bytes_written);
        return static_cast<size_t>(bytes_written);
    }

    // C++23 enhanced close with error handling
    static VoidResult close_socket(int fd) {
        if (close(fd) == -1) {
            return std::unexpected(std::string("Failed to close socket: ") + strerror(errno));
        }
        return {};
    }
};

// Forward declarations
class ContinuationContext;
class ReusableContinuation;
class ContinuationComposer;
class RepeatableContinuation;

// Event types for the selector
enum class EventType {
    READ = EVFILT_READ,
    WRITE = EVFILT_WRITE,
    TIMER = EVFILT_TIMER
};

// Continuation callback type using lambdas - now isomorphic
using Continuation = std::function<void(ContinuationContext&)>;

// Context passed to all continuations for isomorphism
class ContinuationContext {
private:
    int fd_;
    EventType event_type_;
    std::unordered_map<std::string, std::any> data_;

public:
    ContinuationContext(int fd, EventType event_type)
        : fd_(fd), event_type_(event_type) {}

    int fd() const { return fd_; }
    EventType event_type() const { return event_type_; }

    // Generic data storage for continuation state
    template<typename T>
    void set_data(const std::string& key, T value) {
        data_[key] = value;
    }

    template<typename T>
    T get_data(const std::string& key, T default_value = T{}) const {
        auto it = data_.find(key);
        if (it != data_.end()) {
            try {
                return std::any_cast<T>(it->second);
            } catch (const std::bad_any_cast&) {
                return default_value;
            }
        }
        return default_value;
    }

    // Check if data exists
    bool has_data(const std::string& key) const {
        return data_.find(key) != data_.end();
    }

    // Remove data
    void remove_data(const std::string& key) {
        data_.erase(key);
    }
};

// Reusable continuation factory
class ReusableContinuation {
private:
    std::function<Continuation()> factory_;
    std::unordered_map<int, Continuation> instances_;
    std::mutex mutex_;

public:
    // Create from lambda factory
    ReusableContinuation(std::function<Continuation()> factory)
        : factory_(factory) {}

    // Get or create continuation for specific fd
    Continuation get_for_fd(int fd) {
        std::lock_guard<std::mutex> lock(mutex_);
        auto it = instances_.find(fd);
        if (it == instances_.end()) {
            instances_[fd] = factory_();
        }
        return instances_[fd];
    }

    // Remove continuation for fd
    void remove_for_fd(int fd) {
        std::lock_guard<std::mutex> lock(mutex_);
        instances_.erase(fd);
    }

    // Clear all instances
    void clear() {
        std::lock_guard<std::mutex> lock(mutex_);
        instances_.clear();
    }
};

// Continuation composer for chaining
class ContinuationComposer {
private:
    std::vector<Continuation> continuations_;

public:
    ContinuationComposer& then(Continuation next) {
        continuations_.push_back(next);
        return *this;
    }

    Continuation compose() {
        return [continuations = this->continuations_](ContinuationContext& ctx) {
            for (const auto& continuation : continuations) {
                continuation(ctx);
            }
        };
    }
};

// Repeatable continuation wrapper
class RepeatableContinuation {
private:
    Continuation base_continuation_;
    std::atomic<int> call_count_{0};
    int max_calls_;
    std::function<bool(ContinuationContext&)> repeat_condition_;

public:
    RepeatableContinuation(Continuation base, int max_calls = -1,
                          std::function<bool(ContinuationContext&)> condition = nullptr)
        : base_continuation_(base), max_calls_(max_calls), repeat_condition_(condition) {}

    Continuation get() {
        return [this](ContinuationContext& ctx) {
            int current_count = call_count_.fetch_add(1);

            // Check if we should repeat
            bool should_repeat = true;
            if (max_calls_ > 0 && current_count >= max_calls_) {
                should_repeat = false;
            }
            if (repeat_condition_ && !repeat_condition_(ctx)) {
                should_repeat = false;
            }

            // Execute base continuation
            base_continuation_(ctx);

            // Set repeat flag in context
            ctx.set_data("should_repeat", should_repeat);
        };
    }

    int call_count() const {
        return call_count_.load();
    }

    void reset() {
        call_count_.store(0);
    }
};

// Selector server class with enhanced continuation support
class SelectorServer {
private:
    int kqueue_fd_;
    std::unordered_map<int, Continuation> read_handlers_;
    std::unordered_map<int, Continuation> write_handlers_;
    std::unordered_map<int, Continuation> timer_handlers_;
    std::unordered_map<int, ContinuationContext> active_contexts_;
    bool running_;
    std::mutex context_mutex_;

    // Set file descriptor to non-blocking mode
    bool set_nonblocking(int fd) {
        int flags = fcntl(fd, F_GETFL, 0);
        if (flags == -1) return false;
        return fcntl(fd, F_SETFL, flags | O_NONBLOCK) != -1;
    }

    // Create or get context for fd
    ContinuationContext& get_context(int fd, EventType event_type) {
        std::lock_guard<std::mutex> lock(context_mutex_);
        auto it = active_contexts_.find(fd);
        if (it == active_contexts_.end()) {
            auto [new_it, _] = active_contexts_.emplace(fd, ContinuationContext(fd, event_type));
            return new_it->second;
        }
        return it->second;
    }

public:
    SelectorServer() : kqueue_fd_(-1), running_(false) {
        kqueue_fd_ = kqueue();
        if (kqueue_fd_ == -1) {
            throw std::runtime_error("Failed to create kqueue: " + std::string(strerror(errno)));
        }
    }

    ~SelectorServer() {
        if (kqueue_fd_ != -1) {
            close(kqueue_fd_);
        }
    }

    // Register a file descriptor for reading with a continuation
    bool register_read(int fd, Continuation continuation) {
        if (!set_nonblocking(fd)) {
            std::cerr << "Failed to set non-blocking mode for fd " << fd << std::endl;
            return false;
        }

        struct kevent event;
        EV_SET(&event, fd, EVFILT_READ, EV_ADD | EV_ENABLE, 0, 0, nullptr);

        if (kevent(kqueue_fd_, &event, 1, nullptr, 0, nullptr) == -1) {
            std::cerr << "Failed to register read event for fd " << fd << ": " << strerror(errno) << std::endl;
            return false;
        }

        read_handlers_[fd] = continuation;
        return true;
    }

    // Register a file descriptor for writing with a continuation
    bool register_write(int fd, Continuation continuation) {
        if (!set_nonblocking(fd)) {
            std::cerr << "Failed to set non-blocking mode for fd " << fd << std::endl;
            return false;
        }

        struct kevent event;
        EV_SET(&event, fd, EVFILT_WRITE, EV_ADD | EV_ENABLE, 0, 0, nullptr);

        if (kevent(kqueue_fd_, &event, 1, nullptr, 0, nullptr) == -1) {
            std::cerr << "Failed to register write event for fd " << fd << ": " << strerror(errno) << std::endl;
            return false;
        }

        write_handlers_[fd] = continuation;
        return true;
    }

    // Register a timer with a continuation
    bool register_timer(int ident, uint64_t milliseconds, Continuation continuation) {
        struct kevent event;
        EV_SET(&event, ident, EVFILT_TIMER, EV_ADD | EV_ENABLE, 0, milliseconds, nullptr);

        if (kevent(kqueue_fd_, &event, 1, nullptr, 0, nullptr) == -1) {
            std::cerr << "Failed to register timer for ident " << ident << ": " << strerror(errno) << std::endl;
            return false;
        }

        timer_handlers_[ident] = continuation;
        return true;
    }

    // Register with reusable continuation
    bool register_read_reusable(int fd, ReusableContinuation& reusable) {
        return register_read(fd, reusable.get_for_fd(fd));
    }

    bool register_write_reusable(int fd, ReusableContinuation& reusable) {
        return register_write(fd, reusable.get_for_fd(fd));
    }

    // Unregister a file descriptor
    void unregister(int fd) {
        // Remove from kqueue
        struct kevent event;
        EV_SET(&event, fd, EVFILT_READ, EV_DELETE, 0, 0, nullptr);
        kevent(kqueue_fd_, &event, 1, nullptr, 0, nullptr);

        EV_SET(&event, fd, EVFILT_WRITE, EV_DELETE, 0, 0, nullptr);
        kevent(kqueue_fd_, &event, 1, nullptr, 0, nullptr);

        // Remove handlers
        read_handlers_.erase(fd);
        write_handlers_.erase(fd);
        timer_handlers_.erase(fd);

        // Clean up context
        std::lock_guard<std::mutex> lock(context_mutex_);
        active_contexts_.erase(fd);
    }

    // Get number of active contexts
    size_t get_active_context_count() const {
        std::lock_guard<std::mutex> lock(const_cast<std::mutex&>(context_mutex_));
        return active_contexts_.size();
    }

    // Main event loop with isomorphic continuation support
    void run() {
        running_ = true;
        const int MAX_EVENTS = 64;
        struct kevent events[MAX_EVENTS];

        std::cout << std::format("Selector server started with isomorphic continuations. Waiting for events...\n");

        while (running_) {
            int num_events = kevent(kqueue_fd_, nullptr, 0, events, MAX_EVENTS, nullptr);

            if (num_events == -1) {
                if (errno == EINTR) continue; // Interrupted, try again
                std::cerr << "kevent error: " << strerror(errno) << std::endl;
                break;
            }

            for (int i = 0; i < num_events; ++i) {
                int fd = static_cast<int>(events[i].ident);
                uint32_t filter = events[i].filter;

                // Create isomorphic context
                EventType event_type;
                Continuation* handler = nullptr;

                if (filter == EVFILT_READ) {
                    event_type = EventType::READ;
                    auto it = read_handlers_.find(fd);
                    if (it != read_handlers_.end()) {
                        handler = &it->second;
                    }
                } else if (filter == EVFILT_WRITE) {
                    event_type = EventType::WRITE;
                    auto it = write_handlers_.find(fd);
                    if (it != write_handlers_.end()) {
                        handler = &it->second;
                    }
                } else if (filter == EVFILT_TIMER) {
                    event_type = EventType::TIMER;
                    auto it = timer_handlers_.find(fd);
                    if (it != timer_handlers_.end()) {
                        handler = &it->second;
                    }
                }

                if (handler) {
                    auto ctx = get_context(fd, event_type);
                    (*handler)(ctx);

                    // Handle repeatable continuations
                    bool should_repeat = ctx.get_data("should_repeat", false);
                    if (!should_repeat) {
                        // Clean up if continuation indicates it shouldn't repeat
                        unregister(fd);
                    }
                }
            }
        }
    }

    // Stop the server
    void stop() {
        running_ = false;
    }

    // Check if server is running
    bool is_running() const {
        return running_;
    }
};

// TCP Server using the selector
class TCPServer {
private:
    SelectorServer& selector_;
    int listen_fd_;
    std::function<void(int, ContinuationContext&)> accept_handler_;

public:
    TCPServer(SelectorServer& selector, int port)
        : selector_(selector), listen_fd_(-1) {

        // Create listening socket
        listen_fd_ = socket(AF_INET, SOCK_STREAM, 0);
        if (listen_fd_ == -1) {
            throw std::runtime_error("Failed to create socket: " + std::string(strerror(errno)));
        }

        // Set socket options
        int opt = 1;
        if (setsockopt(listen_fd_, SOL_SOCKET, SO_REUSEADDR, &opt, sizeof(opt)) == -1) {
            close(listen_fd_);
            throw std::runtime_error("Failed to set socket options: " + std::string(strerror(errno)));
        }

        // Bind to port
        struct sockaddr_in addr;
        memset(&addr, 0, sizeof(addr));
        addr.sin_family = AF_INET;
        addr.sin_addr.s_addr = INADDR_ANY;
        addr.sin_port = htons(port);

        if (bind(listen_fd_, (struct sockaddr*)&addr, sizeof(addr)) == -1) {
            close(listen_fd_);
            throw std::runtime_error("Failed to bind socket: " + std::string(strerror(errno)));
        }

        // Listen
        if (listen(listen_fd_, SOMAXCONN) == -1) {
            close(listen_fd_);
            throw std::runtime_error("Failed to listen on socket: " + std::string(strerror(errno)));
        }

        std::cout << std::format("TCP Server listening on port {}\n", port);
    }

    ~TCPServer() {
        if (listen_fd_ != -1) {
            close(listen_fd_);
        }
    }

    // Set the accept handler (continuation for new connections)
    void set_accept_handler(std::function<void(int, ContinuationContext&)> handler) {
        accept_handler_ = handler;

        // Register the listening socket for read events
        selector_.register_read(listen_fd_, [this](ContinuationContext& ctx) {
            this->handle_accept(ctx);
        });
    }

private:
    void handle_accept(ContinuationContext& ctx) {
        struct sockaddr_in client_addr;
        socklen_t client_len = sizeof(client_addr);

        int client_fd = accept(listen_fd_, (struct sockaddr*)&client_addr, &client_len);
        if (client_fd == -1) {
            std::cerr << "Failed to accept connection: " << strerror(errno) << std::endl;
            return;
        }

        char client_ip[INET_ADDRSTRLEN];
        inet_ntop(AF_INET, &client_addr.sin_addr, client_ip, INET_ADDRSTRLEN);
        std::cout << "Accepted connection from " << client_ip << ":" << ntohs(client_addr.sin_port)
                  << " (fd: " << client_fd << ")" << std::endl;

        // Call the accept continuation with client fd in context
        if (accept_handler_) {
            ctx.set_data("client_fd", client_fd);
            ctx.set_data("client_ip", std::string(client_ip));
            ctx.set_data("client_port", static_cast<int>(ntohs(client_addr.sin_port)));
            accept_handler_(client_fd, ctx);
        }
    }
};

} // namespace selector

#endif // SELECTOR_SERVER_HPP