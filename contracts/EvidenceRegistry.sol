// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

contract EvidenceRegistry {
    struct EvidenceRecord {
        string fileHash;
        string filename;
        uint256 timestamp;
        address submitter;
        uint256 complaintId;
    }

    mapping(string => EvidenceRecord) private records;
    mapping(uint256 => string[]) private complaintHashes;

    event EvidenceStored(string fileHash, uint256 complaintId, uint256 timestamp);

    function storeEvidence(string memory fileHash, string memory filename, uint256 complaintId) public {
        require(bytes(records[fileHash].fileHash).length == 0, "Evidence already stored");
        records[fileHash] = EvidenceRecord(fileHash, filename, block.timestamp, msg.sender, complaintId);
        complaintHashes[complaintId].push(fileHash);
        emit EvidenceStored(fileHash, complaintId, block.timestamp);
    }

    function getEvidence(string memory fileHash) public view returns (EvidenceRecord memory) {
        return records[fileHash];
    }

    function getComplaintHashes(uint256 complaintId) public view returns (string[] memory) {
        return complaintHashes[complaintId];
    }

    function evidenceExists(string memory fileHash) public view returns (bool) {
        return bytes(records[fileHash].fileHash).length > 0;
    }
}