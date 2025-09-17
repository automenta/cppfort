#ifndef METAVERSEDEMO_H
#define METAVERSEDEMO_H

#include &lt;string&gt;
#include &lt;vector&gt;
#include &lt;memory&gt;
#include &lt;map&gt;
#include &lt;cstdint&gt;

// Forward declarations
class BlackboardMetaverse;
class MetaverseAvatar;
struct KnowledgeFragment;
enum class KnowledgeType;
struct KnowledgeQuery;
struct ExplorationResult;
struct DiscoveryResult;
struct SynthesisResult;
struct SubspaceResult;
struct ContributionResult;

// Simplified - no coroutines, synchronous
class MetaverseDemo {
private:
    std::unique_ptr&lt;BlackboardMetaverse&gt; metaverse_;

public:
    MetaverseDemo();
    void runDemo(); // Synchronous demo
};

class MetaverseConsole {
private:
    std::unique_ptr&lt;BlackboardMetaverse&gt; metaverse_;
    std::shared_ptr&lt;MetaverseAvatar&gt; currentAvatar_;

public:
    MetaverseConsole();
    void start(); // Synchronous console loop
    void processCommand(const std::string&amp; input);
};

// Data structures (simplified)
struct KnowledgeFragment {
    std::string id;
    std::string content;
    KnowledgeType type;
    double confidence;
    std::map&lt;std::string, std::string&gt; metadata;

    KnowledgeFragment(const std::string&amp; i, const std::string&amp; c, KnowledgeType t, double conf)
        : id(i), content(c), type(t), confidence(conf) {}
};

enum class KnowledgeType { FACT, OPINION, QUESTION, SYNTHESIZED, EMERGENT };

struct KnowledgeQuery {
    std::vector&lt;std::string&gt; keywords;
    int64_t timeWindow = 24 * 60 * 60 * 1000; // 24 hours
    double confidenceThreshold = 0.5;
};

struct ExplorationResult {
    std::vector&lt;KnowledgeFragment&gt; results;
    bool success;
    std::string error;

    ExplorationResult(const std::vector&lt;KnowledgeFragment&gt;&amp; r) : results(r), success(true) {}
    ExplorationResult(const std::string&amp; e) : success(false), error(e) {}
};

struct DiscoveryResult {
    std::vector&lt;KnowledgeFragment&gt; knowledge;
    bool success;
    std::string error;
};

struct SynthesisResult {
    KnowledgeFragment knowledge;
    bool success;
    std::string error;
};

struct SubspaceResult {
    // Simplified subspace
    bool success;
    std::string error;
};

struct ContributionResult {
    bool success;
    std::string error;
};

// Placeholder for avatar
struct MetaverseAvatar {
    std::string id;
    std::string pseudonym;
    std::string subspace;
    // Other fields...
};

#endif // METAVERSEDEMO_H
